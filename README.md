# thesis-clean

Prepare a thesis submission from a working folder or Git repository. This Claude Code skill starts with a read-only audit, shows the files and references that need review, and asks which changes to make. Keep citations, contributor credits, and any disclosures required by your institution.

## Install in Claude Code

```text
/plugin marketplace add roe-rho/thesis-clean
/plugin install thesis-clean@thesis-clean
```

Open your thesis folder and run `/thesis-clean:thesis-clean`. If you installed the skill folder directly in your personal skills directory, use `/thesis-clean`. The plugin requires Bash (Git Bash on Windows) and Python 3.8+. Git projects also require Git. History rewriting additionally uses `git-filter-repo`.

## Review and package

The scanner lists helper files, OS and build clutter, matching text locations, co-author trailers, and branch names. It scans at every directory depth. A database cursor, a literature citation, or an acknowledgement may be a legitimate match. The skill shows a plan and asks for approval before backing up and applying edits.

| Output | What you receive |
| --- | --- |
| ZIP | A reviewed snapshot, with approved working edits and additional assets when requested. |
| Fresh repository | The reviewed files in a new repository with one root commit. |
| Rewritten history | A separate copy with selected historical paths or trailer entries removed. Commit IDs can change. |

## Run the scanner on its own

From this checkout, supply the directory you want to inspect. Quoted paths support spaces.

```bash
bash skills/thesis-clean/scripts/audit.sh "/path/to/thesis"
```

Each output line is a JSON record. Text findings include the path, line number and matched keyword. Exit code zero and a final `complete` record indicate the scanner finished, including when findings exist. Errors return a nonzero status.

Run at the Git root for tracked working-file text and local history. A plain folder scan checks regular text files throughout the folder. Both modes inventory filenames, skip Git internals, and report skipped links and nested repositories. Binary or encoded document content, remote-only history, and the completeness of your submission require separate review. The standalone scanner performs the inventory only. Claude guides backup, cleanup, packaging, and verification after you approve a plan.
