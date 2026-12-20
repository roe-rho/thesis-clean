import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

AUDIT = Path(__file__).resolve().parents[1] / "skills/thesis-clean/scripts/audit.py"


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def scan(self):
        output = subprocess.check_output([sys.executable, AUDIT, self.root])
        records = [json.loads(line) for line in output.splitlines()]
        self.assertEqual(records.pop(), {"kind": "complete"})
        return records

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root)

    def test_folder(self):
        deep = self.root / "a/b/c/d/e"
        deep.mkdir(parents=True)
        (deep / "AGENTS.md").write_text("OpenAI")
        (deep / "build.aux").touch()
        (deep / "binary").write_bytes(b"\0Claude")
        self.assertCountEqual([row["kind"] for row in self.scan()],
                              ["scope", "mention", "helper", "clutter"])

    def test_git_scope_and_trailers(self):
        self.git("init", "-q")
        self.assertEqual(self.scan(), [])
        (self.root / "notes").write_text("draft")
        self.git("add", "notes")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "Draft", "-m", "Co-authored-by: Claude <bot@example.org>")
        self.git("branch", "feature/ai-review")
        self.git("branch", "maintenance")
        (self.root / "notes").write_text("updated\nChatGPT\n")
        (self.root / "untracked").write_text("Copilot")
        before = self.git("status", "--porcelain")
        rows = self.scan()
        self.assertCountEqual([r["kind"] for r in rows], ["mention", "co-author", "branch"])
        self.assertIn({"kind": "mention", "path": "notes", "term": "ChatGPT", "line": 2}, rows)
        self.assertEqual(before, self.git("status", "--porcelain"))


if __name__ == "__main__":
    unittest.main()
