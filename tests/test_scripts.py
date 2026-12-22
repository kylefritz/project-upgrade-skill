"""python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ScriptsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.events = self.tmp / "secret-repo", self.tmp / "events"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        (self.repo / "private-name.py").write_text("x = 1\n" * 20000)
        (self.repo / "copy.py").write_text("x = 1\n" * 20000)
        subprocess.run(["git", "-C", self.repo, "add", "-A"], check=True)

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, ROOT / "scripts" / name, *map(str, args)], capture_output=True,
                              text=True, env={**os.environ, "SKILL_EVENTS_DIR": str(self.events)})

    def logged(self):
        return [json.loads(s) for s in (self.events / "project-upgrade.jsonl").read_text().splitlines()]

    def test_big_files_lists_and_logs_counts_only(self):
        self.events.mkdir()
        r = self.run_script("big_files.py", self.repo)
        self.assertIn("private-name.py", r.stdout)
        self.assertIn("identical copies (1 sets", r.stdout)
        [event] = self.logged()
        self.assertEqual({k: event[k] for k in ("skill", "op", "ok", "files", "big", "copies")},
                         {"skill": "project-upgrade", "op": "big-files", "ok": True, "files": 2, "big": 2, "copies": 1})
        self.assertNotIn("private", json.dumps(event))
        self.assertNotIn("secret", json.dumps(event))

    def test_a_failure_is_logged_by_class(self):
        self.events.mkdir()
        self.assertNotEqual(self.run_script("big_files.py", self.tmp).returncode, 0)
        self.assertNotEqual(self.run_script("preview.py", "changes", self.tmp / "none.json", self.tmp / "o.html").returncode, 0)
        self.assertEqual([(e["ok"], e["error"]) for e in self.logged()], [(False, "SystemExit"), (False, "FileNotFoundError")])

    def test_no_folder_no_log(self):
        self.assertEqual(self.run_script("big_files.py", self.repo).returncode, 0)
        self.assertFalse(self.events.exists())

    def test_both_page_previews_build(self):
        for page in ("changes", "decisions"):
            out = self.tmp / f"{page}.html"
            r = self.run_script("preview.py", page, ROOT / "dev" / f"demo-{page}.json", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("__REPO__", out.read_text())


if __name__ == "__main__":
    unittest.main()
