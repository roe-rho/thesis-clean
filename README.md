# thesis-clean

Prepare a thesis submission from a working folder or Git repository. This Codex and Claude Code plugin starts with a read-only audit, shows the files and references that need review, and asks which changes to make. Keep citations, contributor credits, and any disclosures required by your institution.

## Install in Codex

```sh
codex plugin marketplace add roe-rho/thesis-clean
codex plugin add thesis-clean@thesis-clean
```

Start a new chat in the project and invoke the Thesis Clean plugin. Ask it to review the project and show what it would remove. Choose items from the numbered plan. After your reply it backs up and applies the approved changes, then scans again. Packaging is optional.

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

Both modes scan filenames and regular text files, including hidden, ignored and untracked files. Recognized terms include ChatGPT, OpenAI, Codex, Claude, Copilot, Gemini, DeepSeek and other model and tool names. At the Git root the audit also checks local commit messages, author fields, branches, trailers and historical text diffs.

Office and OpenDocument XML parts are inspected for text, comments and properties. PDF text and standard metadata are inspected when the optional Python package `pypdf` is installed. There is no OCR. Review records identify skipped links, binaries, unreadable documents and empty PDF text layers. Embedded objects, remote accounts or chats, and unmarked AI-assisted writing require separate review.

For selected whole files, the bundled `remove.py` prints a preview by default. After approval, the plugin applies the matching plan, saves a verified sibling backup and reports each removal. Inline and document changes are applied by the host agent using the reviewed edits.
