"""Preview selected regular files and apply an explicitly approved preview."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from audit import clutter_file, is_link


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def checked(root, name):
    rel = Path(name)
    if rel.anchor or not rel.parts or ".." in rel.parts or any(
        p.casefold() == ".git" or ":" in p for p in rel.parts
    ):
        raise ValueError(f"Expected a relative project file: {name!r}")
    path = root
    for part in rel.parts:
        if os.name == "nt" and (part.endswith((".", " ")) or "~" in part or Path(part).is_reserved()):
            raise ValueError(f"Ambiguous Windows path: {name!r}")
        path /= part
        if is_link(path) or (path.is_dir() and (path / ".git").exists()):
            raise ValueError(f"Linked path or nested repository: {name!r}")
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {name!r}")
    if not clutter_file(path):
        raise ValueError(f"Only recognized generated clutter is eligible for removal: {name!r}")
    return path


def main(args):
    root = Path(args.root).resolve(strict=True)
    files = {}
    for name in args.files:
        path = checked(root, name)
        files[path.relative_to(root).as_posix()] = digest(path)
    data = json.dumps([str(root), files], sort_keys=True, ensure_ascii=True)
    token = hashlib.sha256(data.encode()).hexdigest()
    if args.approved_plan is None:
        print(json.dumps({"remove": files, "root": str(root), "plan": token}))
        return
    if args.approved_plan != token:
        raise ValueError("Plan changed. Preview the current files and request approval again.")
    if root.parent == root:
        raise ValueError("Choose a project folder with an external backup location.")
    backup = Path(tempfile.mkdtemp(prefix=root.name + "-removed-", dir=root.parent))
    print(json.dumps({"backup": str(backup)}), flush=True)
    for name, expected in files.items():
        target = backup / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(checked(root, name), target)
        if digest(target) != expected:
            raise ValueError(f"Backup verification failed: {name!r}")
    for name, expected in files.items():
        path = checked(root, name)
        if digest(path) != expected:
            raise ValueError(f"File changed before removal: {name!r}")
        path.unlink()
        print(json.dumps({"removed": name}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--approved-plan", help="Digest of the preview the user approved")
    parser.add_argument("files", nargs="+")
    try:
        main(parser.parse_args())
    except (ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
