"""Read-only inventory. Emit one JSON record per finding for unambiguous paths."""
import argparse
import codecs
import fnmatch
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zipfile
from xml.etree import ElementTree

HELPERS = (".claude", "claude.md", "claude.local.md", "agents.md", "gemini.md",
           ".cursor", ".cursorrules", ".windsurf", ".windsurfrules", ".aider*",
           "copilot-instructions.md", "*.instructions.md", ".codex", ".clinerules",
           ".continue", ".roo", ".roomodes", ".cline", ".gemini", ".opencode",
           ".windsurf*", ".github-copilot*", ".kiro", ".amazonq", ".tabnine")
CLUTTER = (".ds_store", "thumbs.db", "*.aux", "*.synctex.gz", "*.fdb_latexmk", "*.fls", "*.pyc")


def clutter_file(path):
    return any(fnmatch.fnmatchcase(path.name.lower(), pattern) for pattern in CLUTTER)
TERMS = (r"claude|anthropic|chat[ -]?gpt|open[ -]?ai|codex|gpt([ ._-]?[0-9][a-z0-9.-]*)?"
         r"|copilot|cursor|gemini|bard|windsurf|codeium|aider|cline|roo[ -]?code|deepseek"
         r"|perplexity|ollama|llama|mistral|qwen|grok|tabnine|midjourney|dall[ -]?e"
         r"|grammarly|quillbot|deepl|notebooklm|hugging[ -]?face|llm|ai|artificial intelligence")
MENTION = re.compile(rb"(?<![A-Za-z0-9])(" + TERMS.encode() + rb")(?![A-Za-z0-9])", re.I)
OFFICE = {".docx", ".pptx", ".xlsx", ".docm", ".pptm", ".xlsm", ".odt", ".ods", ".odp"}


def report(kind, **fields):
    print(json.dumps({"kind": kind, **fields}, ensure_ascii=True))


def git(*args):
    return subprocess.check_output(["git", *args])


def fail(error):
    raise error


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def matches(data, **location):
    seen = set()
    for match in MENTION.finditer(data):
        term = match[0].decode("ascii")
        if term.lower() not in seen:
            report("mention", **location, term=term)
            seen.add(term.lower())


def scan_document(path, rel):
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            for key, value in (reader.metadata or {}).items():
                matches(str(value).encode(), path=rel, metadata=str(key))
            for number, page in enumerate(reader.pages, 1):
                content = page.extract_text() or ""
                matches(content.encode(), path=rel, page=number)
                if not content.strip():
                    report("review", path=rel, page=number, reason="No extractable text")
        except ImportError:
            report("review", path=rel, reason="Install optional pypdf for PDF text and metadata")
        except Exception as error:
            report("review", path=rel, reason=type(error).__name__)
        return
    try:
        with zipfile.ZipFile(path) as archive:
            budget = 64 * 1024 * 1024
            for item in archive.infolist():
                if not item.filename.lower().endswith((".xml", ".rels")):
                    continue
                budget -= item.file_size
                if item.file_size > 8 * 1024 * 1024 or budget < 0:
                    report("review", path=rel, member=item.filename, reason="Document size limit")
                    continue
                tree = ElementTree.fromstring(archive.read(item))
                values = list(tree.itertext())
                location = dict(path=rel, member=item.filename)
                matches((" ".join(values) + "\n" + "".join(values) + "\n" +
                         " ".join(v for e in tree.iter() for v in e.attrib.values())).encode(), **location)
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        report("review", path=rel, reason=type(error).__name__)


def inventory(root, disclosure):
    for folder, dirs, files in os.walk(root, onerror=fail):
        dirs.sort()
        files.sort()
        for name in sorted(dirs + files):
            path = Path(folder, name)
            rel = path.relative_to(root).as_posix()
            lower = name.lower()
            if lower == ".git":
                if name in dirs:
                    dirs.remove(name)
                continue
            if disclosure and MENTION.search(os.fsencode(name)):
                report("name", path=rel)
            if disclosure and any(fnmatch.fnmatchcase(lower, pattern) for pattern in HELPERS):
                report("helper", path=rel)
            if is_link(path):
                report("link-skipped", path=rel)
                if name in dirs:
                    dirs.remove(name)
                continue
            if name in dirs:
                if lower in {".vscode", ".idea", ".ipynb_checkpoints"}:
                    report("packaging-review", path=rel)
                if (path / ".git").exists():
                    report("nested-repo-skipped", path=rel)
                    dirs.remove(name)
                continue
            if path.is_file() and clutter_file(path):
                report("clutter", path=rel)
            if not disclosure:
                continue
            if path.suffix.lower() in OFFICE | {".pdf"} and path.is_file():
                scan_document(path, rel)
                continue
            if path.is_file():
                with path.open("rb") as stream:
                    prefix = stream.read(8192)
                    stream.seek(0)
                    if prefix.startswith((codecs.BOM_UTF32_BE, codecs.BOM_UTF32_LE)):
                        stream = codecs.getreader("utf-32")(stream)
                    elif prefix.startswith((codecs.BOM_UTF16_BE, codecs.BOM_UTF16_LE)):
                        stream = codecs.getreader("utf-16")(stream)
                    elif b"\0" in prefix:
                        report("review", path=rel, reason="Binary file")
                        continue
                    for number, line in enumerate(stream, 1):
                        matches(line.encode() if isinstance(line, str) else line, path=rel, line=number)


def audit(root, disclosure):
    os.chdir(root)
    root = Path.cwd()
    has_git = (root / ".git").exists()
    if disclosure and not has_git:
        report("scope", message="Folder scan without Git history. For Git mode run at the repository root.")
    inventory(root, disclosure)
    if not disclosure or not has_git:
        return
    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        report("scope", message="Shallow clone: only local history is available.")
    for ref in git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").splitlines():
        if MENTION.search(ref):
            report("branch", ref=os.fsdecode(ref))
    fmt = "%H%x00%(trailers:key=Co-authored-by,valueonly,unfold)%x00"
    fields = git("log", "--all", "--format=" + fmt).split(b"\0")
    for commit, values in zip(fields[::2], fields[1::2]):
        if MENTION.search(values) or re.search(rb"\bAI\b", values, re.I):
            report("co-author", commit=commit.strip().decode("ascii"))
    fields = git("log", "--all", "--format=%H%x00%an <%ae>%n%cn <%ce>%n%B%x00").split(b"\0")
    for commit, message in zip(fields[::2], fields[1::2]):
        if MENTION.search(message):
            report("commit-metadata", commit=commit.strip().decode("ascii"))
    pattern = "(^|[^[:alnum:]])(" + TERMS + ")([^[:alnum:]]|$)"
    staged = subprocess.run(["git", "grep", "--cached", "--no-textconv", "-IlziE", "-e", pattern],
                            stdout=subprocess.PIPE)
    if staged.returncode not in (0, 1):
        staged.check_returncode()
    for path in staged.stdout.split(b"\0"):
        if path:
            report("index-mention", path=os.fsdecode(path))
    commits = git("log", "--all", "--full-history", "-m", "--no-ext-diff",
                  "--no-textconv", "-i", "-G" + pattern, "--format=%H").splitlines()
    for commit in dict.fromkeys(commits):
        report("history-diff", commit=commit.decode("ascii"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", default=".")
    parser.add_argument("--disclosure-review", action="store_true", help="Include read-only AI usage leads")
    args = parser.parse_args()
    try:
        audit(args.folder, args.disclosure_review)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Incomplete audit: {error}", file=sys.stderr)
        sys.exit(2)
    report("complete")
