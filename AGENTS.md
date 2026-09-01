# AGENTS.md

Notes for AI agents working in this repo. Keep this short and current — it exists
so a fresh session does not have to re-discover the basics.

## What this is

ContextExporter: a PySide6 desktop utility that packs a Python project into
LLM-ready Markdown and restores it back to disk. Entry point: `main.py` (GUI).

## Layout

- `main.py` — GUI entry point (`ContextExporterApp`).
- `cli/cli.py` — CLI: `python -m cli.cli export …` / `restore …`.
- `core/` — `tracer.py` (AST import tracing), `scanner.py` (extension scan),
  `exporter.py` (`split_and_write`), `restorer.py` (parse + restore), `io_utils.py`.
- `worker/generator_worker.py` — background QThread (export/restore jobs).
- `config/` — `config_manager.py` (`config.ini`).
- `ui/` — Qt widgets. `tests/` — standalone test files.

## Run

- GUI: `python main.py`
- CLI export: `python -m cli.cli export -p <project> -o <out.md> --mode imports --entry main.py [--include-md]`
- CLI restore: `python -m cli.cli restore <file>`
- Tests: **no pytest**. Each file runs itself via `__main__`:
  `python3 tests/<file>.py`. Run all: loop over `tests/test_*.py`.
- Dev deps: `pip install -r requirements.txt` or `pip install -e ".[dev]"` (ruff, pyinstaller).
- Windows build: `pyinstaller --noconfirm ContextExporter.spec` → `dist/ContextExporter.exe`.

## Export format (important)

Files are written as **length-prefixed blocks**, so restore is collision-proof:

```
# {relative_path}
{content length in code points}
{content}
```

- New parser: `core/restorer.py::_parse_new`. Block construction:
  `worker/generator_worker.py` and `cli/cli.py` →
  `f"# {rel}\n{len(content)}\n{content}\n"`.
- The delimiter is a **length**, not a string fence, so content with any number of
  backticks (including four in a row) or `# ` lines restores without loss.
- Legacy four-backtick-fence exports are still read for backward compatibility:
  `core/restorer.py::_parse_legacy` + structural `_is_legacy_format`
  (skips blank and `> [WARNING]` lines between the header and the fence).
- When touching the format, update `tests/test_restorer_format.py` and
  the format section of `README.ru.md`.

## Git / GitHub

- Remote: `origin → https://github.com/YGanchar/ContextExporter.git`.
- `main` is primary; `master` also tracks origin.
- Auth: `gh auth login -w` (HTTPS). `gh` authenticates git pushes automatically via
  the keyring token — **no git credential helper needed**. If git push fails on
  credentials, run `gh auth setup-git`.
- Commit only relevant files. Do NOT commit: `*.png`, `*.odt`, `ContextExporter_*.md`
  (dated export dumps), `build/`, `dist/`, `*.spec` (except tracked `ContextExporter.spec`),
  `config.ini`, `.venv/`, `__pycache__/`. See `.gitignore` and `CONTRIBUTING.md`.
