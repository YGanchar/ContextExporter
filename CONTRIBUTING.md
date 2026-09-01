# Contribution / local setup guide

Local setup, connection to GitHub, and the daily commit/push workflow for
[YGanchar/ContextExporter](https://github.com/YGanchar/ContextExporter).

The tool packs a Python project into LLM-ready Markdown and restores it back to
disk. Entry point: `main.py` (GUI) or `cli/cli.py` (CLI).

---

## Requirements

- Python **3.10+** (developed against 3.13).
- [`gh`](https://cli.github.com/) CLI (used for GitHub auth; the repo authenticates
  git HTTPS pushes automatically through the `gh` keyring token, so no separate
  git credential helper is needed).
- A GitHub account with access to `YGanchar/ContextExporter`.

---

## First connection

```bash
# 1. Clone the repository
git clone https://github.com/YGanchar/ContextExporter.git
cd ContextExporter

# 2. Log in to GitHub via gh (opens a browser).
#    - host: github.com (default)
#    - protocol: HTTPS
#    - authenticate via browser sign-in
gh auth login -w

# gh now authenticates all git HTTPS operations for this repo automatically.
# Verify:
gh auth status
git remote -v          # origin -> https://github.com/YGanchar/ContextExporter.git
```

If `gh auth login` does not wire up git automatically, run:

```bash
gh auth setup-git
```

## Set up the environment

```bash
# Create a virtualenv (skip if you already have .venv)
python3 -m venv .venv
source .venv/bin/activate

# Runtime + dev dependencies (PySide6, ruff, PyInstaller, …)
pip install -r requirements.txt
# or, to also pull the optional [dev] extras:
pip install -e ".[dev]"
```

`.venv/`, `__pycache__/`, `build/`, `dist/`, `*.spec`, and `config.ini` are
git-ignored — do not commit them.

---

## Daily workflow

```bash
# 1. Sync with the remote before starting
git pull --rebase origin main

# 2. Work on a feature branch (main is the primary branch)
git checkout -b fix/short-description

# 3. Make changes, then run the tests (see below)
python3 tests/test_restorer.py
python3 tests/test_restorer_format.py
python3 tests/test_exporter.py
python3 tests/test_tracer.py
python3 tests/test_config_manager.py

# 4. Stage only relevant files (avoid scratch: *.png, *.odt, *.md dumps)
git add <files>

# 5. Commit with a descriptive message
git commit -m "Short summary of the change"

# 6. Push and open a mental note: push to origin
git push -u origin fix/short-description
```

### Branch model

- **`main`** — primary branch, tracks `origin/main`. This is where fixes and
  features land.
- **`master`** — also exists and tracks `origin/master`; keep it in sync if you
  work there, but `main` is the default target.

---

## Running the tests

There is no pytest in this project — each test file is runnable on its own via
its `__main__` block:

```bash
python3 tests/<test_file>.py
```

All suites:

| File | Covers |
| --- | --- |
| `tests/test_tracer.py` | AST import tracing from an entry point |
| `tests/test_exporter.py` | Block assembly and `split_and_write` |
| `tests/test_restorer.py` | Legacy four-backtick format restore |
| `tests/test_restorer_format.py` | New length-prefixed format + detection |
| `tests/test_config_manager.py` | `config.ini` read/write |
| `tests/test_worker_gui.py` | GUI worker (needs PySide6; skipped without it) |

---

## Running the tool

GUI:

```bash
python main.py
```

CLI (mirrors the GUI):

```bash
# Export: pack a project into Markdown
python -m cli.cli export -p /path/to/project -o out.md \
    --mode imports --entry main.py --include-md

# Restore: rebuild the tree from an exported Markdown file
python -m cli.cli restore out.md
```

---

## Export format note

Each file is written as a **length-prefixed block** so restore is collision-proof:

```
# {relative_path}
{content length in code points}
{content}
```

The delimiter is a length, not a string fence, so content containing any number
of backticks (including four in a row) or `# ` lines restores without loss.
Legacy four-backtick-fence exports are still read for backward compatibility.
See `core/restorer.py` and the format section of `README.ru.md`.

---

## Building the Windows executable (optional)

```bash
pip install pyinstaller
pyinstaller --noconfirm ContextExporter.spec
# -> dist/ContextExporter.exe
```

`ContextExporter.spec` excludes unused Qt submodules to keep the bundle small.
CI (`.github/workflows/build-windows.yml`) builds this on `windows-latest` and
attaches the executable + zip + `SHA256SUMS.txt` to `v*` tags.

---

## What NOT to commit

Scratch artifacts are easy to accidentally add. Keep out of commits:

- Screenshots and office notes: `*.png`, `*.odt` in the repo root.
- Export dumps: `ContextExporter_*.md` (only `ContextExporter_imports_context.md`
  is git-ignored; treat the dated dumps as scratch too).
- Build output: `build/`, `dist/`, `*.spec` (except the tracked `ContextExporter.spec`),
  `config.ini`, `.venv/`, `__pycache__/`.

If you are unsure whether a file belongs in the repo, check `git status --porcelain`
and `git check-ignore <file>` before staging.
