import json, os, subprocess, sys, tempfile, threading, unittest, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = tempfile.mkdtemp()
os.environ["TASKHUB_DATA"] = os.path.join(TMP, "tasks.json")
os.environ["HOME"] = TMP
sys.path.insert(0, str(HERE))
import taskhub_store as store  # noqa: E402


class StoreTests(unittest.TestCase):
    def setUp(self):
        for f in Path(TMP).glob("tasks.*"):
            f.unlink()

    def test_add_update_complete_delete(self):
        t = store.add("Write report", "High", "2026-12-31", tags=["Work", "work "])
        self.assertEqual(t["tags"], ["Work", "work"])
        t = store.update(t["id"], status="Completed")
        self.assertEqual(t["doneOn"], store.today())
        t = store.update(t["id"], status="To Do")
        self.assertNotIn("doneOn", t)
        store.delete(t["id"])
        self.assertEqual(store.load()[2], [])

    def test_validation(self):
        with self.assertRaises(ValueError):
            store.add("x", "Urgent")
        with self.assertRaises(ValueError):
            store.add("x", due="31/12/2026")
        with self.assertRaises(ValueError):
            store.add("   ")

    def test_sync_merges_without_clobbering(self):
        a = store.add("From Claude", due="2026-12-30")
        app_task = {"id": 5, "title": "From app", "pri": "Low", "due": "2026-12-31", "status": "To Do", "tags": []}
        _, _, tasks = store.apply_sync([app_task], [])
        self.assertEqual({t["title"] for t in tasks}, {"From Claude", "From app"})
        _, _, tasks = store.apply_sync([], [5])
        self.assertEqual([t["id"] for t in tasks], [a["id"]])

    def test_old_completed_tasks_expire(self):
        t = store.add("Old", status="Completed")
        store.update(t["id"], title="Old")
        data = json.loads(Path(os.environ["TASKHUB_DATA"]).read_text())
        data["tasks"][0]["doneOn"] = "2020-01-01"
        Path(os.environ["TASKHUB_DATA"]).write_text(json.dumps(data))
        store.add("Trigger purge")
        self.assertEqual([x["title"] for x in store.load()[2]], ["Trigger purge"])


class McpTests(unittest.TestCase):
    def test_protocol(self):
        env = dict(os.environ)
        proc = subprocess.Popen([sys.executable, str(HERE / "taskhub_mcp.py")], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, text=True, env=env)

        def rpc(i, method, params=None):
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}) + "\n")
            proc.stdin.flush()
            return json.loads(proc.stdout.readline())

        self.assertEqual(rpc(1, "initialize", {"protocolVersion": "2025-03-26"})["result"]["serverInfo"]["name"], "taskhub")
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        names = [t["name"] for t in rpc(2, "tools/list")["result"]["tools"]]
        self.assertIn("add_task", names)
        r = rpc(3, "tools/call", {"name": "add_task", "arguments": {"title": "Via MCP", "priority": "High"}})
        self.assertIn("Via MCP", r["result"]["content"][0]["text"])
        r = rpc(4, "tools/call", {"name": "add_task", "arguments": {"title": "Bad", "priority": "Nope"}})
        self.assertTrue(r["result"]["isError"])
        r = rpc(5, "tools/call", {"name": "list_tasks", "arguments": {"priority": "High"}})
        self.assertIn("Via MCP", r["result"]["content"][0]["text"])
        proc.stdin.close()
        proc.wait(timeout=5)


class ServerTests(unittest.TestCase):
    def test_auth_and_sync(self):
        cfg = Path(TMP, ".config", "taskhub")
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "token").write_text("secret")
        env = dict(os.environ, TASKHUB_PORT="47999")
        proc = subprocess.Popen([sys.executable, str(HERE / "taskhub_server.py")], env=env)
        try:
            import time
            for _ in range(30):
                try:
                    urllib.request.urlopen("http://127.0.0.1:47999/api/ping", timeout=1)
                    break
                except OSError:
                    time.sleep(.1)

            def post(token):
                req = urllib.request.Request("http://127.0.0.1:47999/api/sync", data=b'{"upserts":[],"deletes":[]}',
                                             headers={"X-TaskHub-Token": token}, method="POST")
                return urllib.request.urlopen(req, timeout=3)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                post("wrong")
            self.assertEqual(ctx.exception.code, 401)
            self.assertEqual(post("secret").status, 200)
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
