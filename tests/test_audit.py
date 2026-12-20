import json
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

AUDIT = Path(__file__).resolve().parents[1] / "skills/thesis-clean/scripts/audit.py"


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def scan(self, *options):
        output = subprocess.check_output([sys.executable, AUDIT, self.root, *options])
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
        self.assertEqual(self.scan(), [{"kind": "clutter", "path": "a/b/c/d/e/build.aux"}])
        self.assertCountEqual([row["kind"] for row in self.scan("--disclosure-review")],
                              ["scope", "mention", "helper", "clutter", "review"])

    def test_document(self):
        with zipfile.ZipFile(self.root / "paper.docx", "w") as archive:
            archive.writestr("word/comments.xml", "<p><t>Chat</t><t>GPT</t></p>")
        self.assertIn({"kind": "mention", "path": "paper.docx", "member": "word/comments.xml",
                       "term": "ChatGPT"}, self.scan("--disclosure-review"))

    @unittest.skipUnless(importlib.util.find_spec("pypdf"), "optional pypdf")
    def test_pdf_metadata_and_image_only_review(self):
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.add_metadata({"/Creator": "OpenAI"})
        with (self.root / "paper.pdf").open("wb") as stream:
            writer.write(stream)
        rows = self.scan("--disclosure-review")
        self.assertIn({"kind": "mention", "path": "paper.pdf", "metadata": "/Creator",
                       "term": "OpenAI"}, rows)
        self.assertTrue(any(r.get("page") == 1 and r["kind"] == "review" for r in rows))

    def test_removal_requires_current_review_and_preserves_backup(self):
        project = self.root / "project"
        project.mkdir()
        selected = project / "draft.aux"
        selected.write_text("original")
        keep = project / "paper.tex"
        keep.write_text("keep")
        command = [sys.executable, AUDIT.with_name("remove.py"), "--root", project]
        refused = subprocess.run(command + ["--", keep.name], capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        def preview():
            return json.loads(subprocess.check_output(command + ["--", selected.name]))["plan"]
        token = preview()
        self.assertEqual(selected.read_text(), "original")
        selected.write_text("updated")
        stale = subprocess.run(command + ["--approved-plan", token, "--", selected.name], capture_output=True)
        self.assertNotEqual(stale.returncode, 0)
        self.assertEqual(selected.read_text(), "updated")
        output = subprocess.check_output(command + ["--approved-plan", preview(), "--", selected.name])
        backup = Path(json.loads(output.splitlines()[0])["backup"])
        self.assertEqual((backup / selected.name).read_text(), "updated")
        self.assertFalse(selected.exists())
        self.assertEqual(keep.read_text(), "keep")

    def test_git_scope_and_trailers(self):
        self.git("init", "-q")
        self.assertEqual(self.scan(), [])
        (self.root / "notes").write_text("CHATGPT")
        self.git("add", "notes")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "Draft", "-m", "Co-authored-by: Claude <bot@example.org>")
        self.git("branch", "feature/ai-review")
        self.git("branch", "maintenance")
        (self.root / "notes").write_text("updated\nChatGPT\n")
        (self.root / "untracked").write_text("Copilot")
        before = self.git("status", "--porcelain")
        self.assertEqual(self.scan(), [])
        rows = self.scan("--disclosure-review")
        self.assertCountEqual([r["kind"] for r in rows],
                              ["mention", "mention", "co-author", "branch", "index-mention",
                               "history-diff", "commit-metadata"])
        self.assertIn({"kind": "mention", "path": "notes", "term": "ChatGPT", "line": 2}, rows)
        self.assertEqual(before, self.git("status", "--porcelain"))


if __name__ == "__main__":
    unittest.main()
