#!/usr/bin/env python3
"""MCP server (stdio) that lets an AI assistant read and manage TaskHub tasks.

It works on the same file the TaskHub app uses, so changes show up in the app
within a couple of seconds. Standard library only.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taskhub_store as store

PRI = {"type": "string", "enum": list(store.PRIORITIES)}
STATUS = {"type": "string", "enum": list(store.STATUSES)}
DATE = {"type": "string", "description": "Date as YYYY-MM-DD"}
TAGS = {"type": "array", "items": {"type": "string"}}

TOOLS = [
    {"name": "list_tasks",
     "description": "List TaskHub tasks, sorted by deadline. Open tasks only (To Do and In Progress) unless include_completed is true. Also returns today's date.",
     "inputSchema": {"type": "object", "properties": {
         "status": STATUS, "priority": PRI, "tag": {"type": "string"},
         "due_before": DATE, "due_after": DATE, "query": {"type": "string", "description": "Text to find in titles"},
         "include_completed": {"type": "boolean"}}}},
    {"name": "add_task",
     "description": "Add a task. Priority defaults to Medium, deadline to today, status to To Do.",
     "inputSchema": {"type": "object", "required": ["title"], "properties": {
         "title": {"type": "string"}, "priority": PRI, "due": DATE, "status": STATUS, "tags": TAGS}}},
    {"name": "update_task",
     "description": "Change any fields of a task by id. Setting status to Completed finishes it.",
     "inputSchema": {"type": "object", "required": ["id"], "properties": {
         "id": {"type": "integer"}, "title": {"type": "string"}, "priority": PRI,
         "due": DATE, "status": STATUS, "tags": TAGS}}},
    {"name": "complete_task", "description": "Mark a task as completed.",
     "inputSchema": {"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}},
    {"name": "delete_task", "description": "Permanently delete a task. Ask the user first unless they requested it.",
     "inputSchema": {"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}},
    {"name": "list_tags", "description": "List all tags in use, with how many open tasks use each.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def show(t):
    return {"id": t["id"], "title": t["title"], "priority": t["pri"], "due": t["due"],
            "status": t["status"], "tags": t.get("tags", []), **({"completed_on": t["doneOn"]} if "doneOn" in t else {})}


def call(name, a):
    if name == "list_tasks":
        _, _, tasks = store.load()
        out = []
        for t in sorted(tasks, key=lambda t: (t["due"], t["id"])):
            if t["status"] == "Completed" and not (a.get("include_completed") or a.get("status") == "Completed"):
                continue
            if a.get("status") and t["status"] != a["status"]: continue
            if a.get("priority") and t["pri"] != a["priority"]: continue
            if a.get("tag") and a["tag"].lower() not in [x.lower() for x in t.get("tags", [])]: continue
            if a.get("due_before") and not t["due"] <= a["due_before"]: continue
            if a.get("due_after") and not t["due"] >= a["due_after"]: continue
            if a.get("query") and a["query"].lower() not in t["title"].lower(): continue
            out.append(show(t))
        return {"today": store.today(), "count": len(out), "tasks": out}
    if name == "add_task":
        return show(store.add(a["title"], a.get("priority", "Medium"), a.get("due"), a.get("status", "To Do"), a.get("tags")))
    if name == "update_task":
        return show(store.update(a["id"], title=a.get("title"), pri=a.get("priority"), due=a.get("due"),
                                 status=a.get("status"), tags=a.get("tags")))
    if name == "complete_task":
        return show(store.update(a["id"], status="Completed"))
    if name == "delete_task":
        return {"deleted": show(store.delete(a["id"]))}
    if name == "list_tags":
        counts = {}
        for t in store.load()[2]:
            if t["status"] != "Completed":
                for g in t.get("tags", []):
                    counts[g] = counts.get(g, 0) + 1
        return counts
    raise KeyError("Unknown tool " + name)


def reply(msg_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": msg_id}
    msg.update({"error": error} if error else {"result": result})
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def handle(msg):
    method, msg_id = msg.get("method"), msg.get("id")
    if msg_id is None:
        return  # notifications need no reply
    if method == "initialize":
        version = (msg.get("params") or {}).get("protocolVersion", "2024-11-05")
        return reply(msg_id, {"protocolVersion": version, "capabilities": {"tools": {}},
                              "serverInfo": {"name": "taskhub", "version": "1.0.0"}})
    if method == "ping":
        return reply(msg_id, {})
    if method == "tools/list":
        return reply(msg_id, {"tools": TOOLS})
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            data = call(p.get("name"), p.get("arguments") or {})
            return reply(msg_id, {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]})
        except (KeyError, ValueError, TypeError) as err:
            return reply(msg_id, {"isError": True, "content": [{"type": "text", "text": str(err).strip("'\"")}]})
    reply(msg_id, error={"code": -32601, "message": "Method not found: %s" % method})


if __name__ == "__main__":
    for line in sys.stdin:
        line = line.strip()
        if line:
            try:
                handle(json.loads(line))
            except json.JSONDecodeError:
                pass
