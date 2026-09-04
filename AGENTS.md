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

- GUI: `python main.py` (headless-проверка: `QT_QPA_PLATFORM=offscreen timeout 10 python main.py` —
  процесс должен прожить таймаут и быть убитым, без трейсбеков в stderr).
- CLI export: `python -m cli.cli export -p <project> -o <out.md> --mode imports --entry main.py [--include-md]`
- CLI restore: `python -m cli.cli restore -i <file.md> -p <target_dir>`
- Тесты: **без pytest**. Каждый файл самодостаточен через `__main__`:
  `python3 tests/<file>.py`; все сразу — цикл по `tests/test_*.py`. Зелёными
  считаются только «N/N passed» в каждом.
- Round-trip проверка руками (после правок экспорта/рестора — обязательно):
  `export → restore → diff -r` на тестовом каталоге; целостность сверять по хэшам.
- Dev deps: `pip install -r requirements.txt` or `pip install -e ".[dev]"` (ruff, pyinstaller).
- Windows build: `pyinstaller --noconfirm ContextExporter.spec` → `dist/ContextExporter.exe`.

## Сканирование и исключения (важно)

- Единый список исключений — `ALWAYS_EXCLUDE` в `core/tracer.py`, его же
  использует сканер `core/scanner.py` для режима `all`.
- Аудит 2026-09-04: в списке не было `.verify-venv`, и «all»-экспорт
  LLM-Control-v2 выдавал 876 файлов / 116 МБ, из которых 853 — site-packages
  мусор (реальных — 23). Сейчас `.verify-venv`, `.tox`, `.ruff_cache`, `.eggs`,
  `.hg`, `.svn` добавлены (покрыто `tests/test_scanner.py`). Появится новый
  скрытый каталог с зависимостями — дополнять список, а не менять точечно код.
- Расширения по умолчанию — единый источник `config/config_manager.py::DEFAULTS`
  (сканер импортирует их оттуда); не дублировать списки в других модулях.

## Фича --archive и границы инструмента

- `contextexporter export --archive` — архив проекта целиком: пресет
  расширений `archive_extensions` + файлы без расширений `extra_files` из
  config.ini, по умолчанию одной частью (`SINGLE_PART_CHUNK_UNITS` в cli.py).
- `extra_files` — **настройка конкретного проекта** (дефолт пустой): для
  LLM-Control-v2 это `.gitignore,llmctl`, для других — своё. Не возвращать
  проект-специфичные пути в DEFAULTS.
- Явный `--ext` перекрывает пресет расширений (с note в stderr), явный
  `--chunk` перекрывает режим «одной частью».
- Консольная команда `contextexporter` объявлена в `pyproject.toml`
  (`[project.scripts]`); до `pip install .` работает только
  `python -m cli.cli`. Версия пакета держится синхронной с CHANGELOG (2.1.0).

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
