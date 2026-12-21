"""Shared task storage for TaskHub.

Tasks live in one JSON file (default ~/.config/taskhub/tasks.json). The sync
server and the MCP server both go through this module, so they never disagree.
Writes are atomic and guarded by a file lock.
"""
import fcntl, json, os, re, tempfile, time
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

DATA = Path(os.environ.get("TASKHUB_DATA") or Path.home() / ".config" / "taskhub" / "tasks.json")
PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("To Do", "In Progress", "Completed")
KEEP_COMPLETED_DAYS = 30
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def today():
    return date.today().isoformat()


def valid_date(value):
    if not isinstance(value, str) or not _DATE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def clean(task, existing=None):
    """Return a validated copy of a task, or raise ValueError."""
    t = dict(existing or {})
    t.update({k: v for k, v in task.items() if v is not None})
    if not isinstance(t.get("id"), int) or isinstance(t.get("id"), bool):
        raise ValueError("id must be an integer")
    title = str(t.get("title", "")).strip()[:200]
    if not title:
        raise ValueError("title is required")
    if t.get("pri") not in PRIORITIES:
        raise ValueError("priority must be one of " + ", ".join(PRIORITIES))
    if t.get("status") not in STATUSES:
        raise ValueError("status must be one of " + ", ".join(STATUSES))
    if not valid_date(t.get("due")):
        raise ValueError("due must be a date like 2026-12-31")
    tags = t.get("tags") or []
    if isinstance(tags, str):
        tags = [x for x in tags.split(",")]
    tags = list(dict.fromkeys(str(x).strip()[:40] for x in tags if str(x).strip()))[:20]
    out = {"id": t["id"], "title": title, "pri": t["pri"], "due": t["due"], "status": t["status"], "tags": tags}
    if t["status"] == "Completed":
        out["doneOn"] = t["doneOn"] if valid_date(t.get("doneOn")) else today()
    return out


@contextmanager
def _lock():
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA.with_suffix(".lock"), "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _read():
    try:
        d = json.loads(DATA.read_text())
        return True, int(d.get("rev", 0)), list(d.get("tasks", []))
    except FileNotFoundError:
        return False, 0, []
    except (ValueError, OSError):
        # A damaged file is kept aside instead of being overwritten.
        try:
            DATA.rename(DATA.with_suffix(".corrupt-%d" % time.time()))
        except OSError:
            pass
        return False, 0, []


def _write(rev, tasks):
    fd, tmp = tempfile.mkstemp(dir=DATA.parent, prefix=".tasks-")
    with os.fdopen(fd, "w") as fh:
        json.dump({"rev": rev, "tasks": tasks}, fh, indent=2)
    os.replace(tmp, DATA)


def _expired(t):
    if t.get("status") != "Completed" or not valid_date(t.get("doneOn")):
        return False
    return date.fromisoformat(t["doneOn"]) < date.today() - timedelta(days=KEEP_COMPLETED_DAYS)


def load():
    """Return (exists, rev, tasks) without changing anything."""
    with _lock():
        return _read()


def mutate(fn):
    """Run fn(tasks) -> result under the lock; saves if fn changed the list."""
    with _lock():
        exists, rev, tasks = _read()
        before = json.dumps(tasks, sort_keys=True)
        tasks = [t for t in tasks if not _expired(t)]
        result = fn(tasks)
        if json.dumps(tasks, sort_keys=True) != before or not exists:
            rev += 1
            _write(rev, tasks)
        return result, rev, tasks


def apply_sync(upserts, deletes):
    """Merge changes from the app. Returns (exists_before, rev, tasks)."""
    exists = load()[0]

    def fn(tasks):
        by_id = {t["id"]: i for i, t in enumerate(tasks)}
        for raw in upserts:
            t = clean(raw)
            if t["id"] in by_id:
                tasks[by_id[t["id"]]] = t
            else:
                by_id[t["id"]] = len(tasks)
                tasks.append(t)
        gone = {i for i in deletes if isinstance(i, int)}
        tasks[:] = [t for t in tasks if t["id"] not in gone]

    if not upserts and not deletes and not exists:
        return False, 0, []
    _, rev, tasks = mutate(fn)
    return exists, rev, tasks


def new_id(tasks):
    return max([int(time.time() * 1000)] + [t["id"] + 1 for t in tasks])


def add(title, pri="Medium", due=None, status="To Do", tags=None):
    def fn(tasks):
        t = clean({"id": new_id(tasks), "title": title, "pri": pri, "due": due or today(),
                   "status": status, "tags": tags or []})
        tasks.append(t)
        return t
    return mutate(fn)[0]


def update(task_id, **fields):
    def fn(tasks):
        for i, t in enumerate(tasks):
            if t["id"] == task_id:
                merged = dict(t)
                merged.update({k: v for k, v in fields.items() if v is not None})
                if fields.get("status") and fields["status"] != "Completed":
                    merged.pop("doneOn", None)
                if fields.get("status") == "Completed" and t["status"] != "Completed":
                    merged["doneOn"] = today()
                tasks[i] = clean(merged)
                return tasks[i]
        raise KeyError("No task with id %s" % task_id)
    return mutate(fn)[0]


def delete(task_id):
    def fn(tasks):
        for i, t in enumerate(tasks):
            if t["id"] == task_id:
                return tasks.pop(i)
        raise KeyError("No task with id %s" % task_id)
    return mutate(fn)[0]
