# thesis-clean

Review generated build clutter before submitting a thesis. The plugin preserves AI-use disclosures, citations, contributor credit and Git history.

## Review and remove

1. Open your project and ask Thesis Clean to review submission clutter. The default scan looks for OS metadata, Python bytecode and LaTeX intermediates. It also identifies editor settings and notebook checkpoints for ZIP review.
2. Review the numbered list and choose which generated files to remove. A filename match alone does not establish that a file is disposable.
3. The plugin checks the approved file hashes, backs up the files outside the project, removes them and scans again. It reports the backup location.

Ask for a submission ZIP if needed. Review its manifest, including the declaration and any required untracked assets. The source repository retains its history and co-author trailers.

## Optional AI-use declaration review

Ask for a disclosure review when preparing your declaration. This read-only scan can surface tool references in working files, Office documents, PDF text and metadata (with optional `pypdf`), and local commits. Its findings are leads to check against your own records. An AI thesis can mention Qwen or Ollama throughout without using either tool to write it. Confirm the applicable declaration requirements with your supervisor.

## Install in Codex

```sh
codex plugin marketplace add roe-rho/thesis-clean
codex plugin add thesis-clean@thesis-clean
```

Open a new project chat and ask Thesis Clean to review build clutter.

## Install in Claude Code

```text
/plugin marketplace add roe-rho/thesis-clean
/plugin install thesis-clean@thesis-clean
```

Run `/thesis-clean:thesis-clean` in the project.

## Run a read-only audit directly

With Python 3.8 or later, from the plugin checkout:

```sh
python skills/thesis-clean/scripts/audit.py "/path/to/thesis"
python skills/thesis-clean/scripts/audit.py --disclosure-review "/path/to/thesis"
```

The scanner emits JSON lines and ends a successful run with a `complete` record. The optional Git review uses Git when run at the repository root.
