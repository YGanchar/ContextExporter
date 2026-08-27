# ContextExporter

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![GUI: PySide6](https://img.shields.io/badge/GUI-PySide6-41cd52.svg)](https://doc.qt.io/qtforpython/)

A small desktop utility that packs a Python project into **LLM-ready Markdown** — and restores the
project back to disk from that Markdown.

Useful when you need to hand an entire codebase to an LLM: instead of pasting files one by one, you
get one (or several) self-contained Markdown documents that fit the model's context window.

> Русская версия: [README.ru.md](README.ru.md)

<p align="center">
  <img src="docs/screenshot.png" alt="ContextExporter main window in Export mode" width="724">
</p>

---

## Table of contents

- [Why](#why)
- [Features](#features)
- [Installation](#installation)
  - [Windows: prebuilt executable](#windows-prebuilt-executable)
  - [From source](#from-source)
- [Usage](#usage)
- [Output format](#output-format)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [How it works](#how-it-works)
- [Building a standalone executable](#building-a-standalone-executable)
- [Limitations](#limitations)
- [License](#license)

---

## Why

Feeding a project to a language model is annoying: you either paste files manually and lose the
structure, or dump everything and blow past the context limit.

ContextExporter does two things well:

1. **Export** — walks the project (either along the real import graph, or by file extension), reads
   the files, and writes a Markdown document with a header, a file tree, and every file in a fenced
   block. Large exports are split into parts **on module boundaries**, so no file is ever cut in
   half, and every part repeats the header + tree so it stays self-contained.
2. **Restore** — parses such a Markdown document back and writes the files into a target folder,
   recreating the directory tree.

That makes the Markdown a lossless, human-readable transport format for a codebase: export it, paste
it into a chat, get modified code back, restore it.

## Features

**Export**

- Two scan modes:
  - `imports` — starts from an entry point and follows the **import graph** using Python's `ast`
    module. Only modules that actually belong to the project are collected; third-party and stdlib
    imports are skipped. Relative imports (`from . import x`, `from ..pkg import y`) and namespace
    packages without `__init__.py` are resolved.
  - `all` — scans the whole folder recursively by file extension.
- Optional inclusion of Markdown files (`.md`) in either mode.
- Automatic splitting into parts with a configurable chunk size (in units of 4096 bytes), always on
  module boundaries. A module larger than the limit gets its own part with an explicit warning
  instead of being truncated.
- Noise directories are always excluded: `.git`, `__pycache__`, `build`, `dist`, `.venv`, `venv`,
  `node_modules`, `.idea`, `.vscode`, `.pytest_cache`, `.mypy_cache`, `.env`, `.DS_Store` and more.
- Encoding fallback chain (`utf-8` → `utf-8-sig` → `latin-1`) so odd files don't break the run.

**Restore**

- Rebuilds the full directory tree from the Markdown document.
- Optional recursive creation of `__init__.py` files for restored Python packages.
- Path traversal protection: entries that would escape the target directory are rejected.

**GUI**

- Drag & drop a folder onto the window to set it as the source.
- Recent projects list (last 5).
- Output filename suggestion based on project name and scan mode.
- Background worker thread with a live progress bar, a log pane, and a working **Cancel** button.
- All settings persist in `config.ini`.

## Installation

### Windows: prebuilt executable

Grab `ContextExporter.exe` from the [latest release](https://github.com/YGanchar/ContextExporter/releases/latest)
and run it — no Python installation required. It is a single self-contained file; `config.ini` is
created next to the executable on first launch, so keep it in its own folder.

The binary is unsigned, so SmartScreen may warn on first launch (*More info → Run anyway*). Each
release ships `SHA256SUMS.txt` if you want to verify the download:

```powershell
Get-FileHash ContextExporter-windows-x64.zip -Algorithm SHA256
```

### From source

Requires **Python 3.10 or newer**.

```bash
git clone https://github.com/YGanchar/ContextExporter.git
cd ContextExporter

python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

## Usage

Launch the GUI from the repository root:

```bash
python main.py
```

### Export a project

1. Set **Mode** to `Export`.
2. Pick the **Source Folder** — browse, drag & drop the folder onto the window, or choose from
   *Recent*.
3. Choose a **Scan Mode**:
   - `imports` — also fill in **Entry point** (path relative to the source folder, e.g. `main.py`).
     Required for this mode.
   - `all` — no entry point needed; the **Extensions** field controls what is collected.
4. Set the **Output File** (`.md`), or press **Suggest** for `<project>_<mode>_context.md`.
5. Optionally tick *Include Markdown files* and adjust **Chunk size**.
6. Press **Start Export**.

If the content exceeds one chunk, you get `output.md`, `output_part2.md`, `output_part3.md`, … Each
part begins with the same header and file tree.

### Restore a project

1. Set **Mode** to `Restore`.
2. Pick the **Target Folder** — it is created if it does not exist.
3. Select the **Input File** (the exported `.md`).
4. Optionally tick *Create `__init__.py` recursively*.
5. Press **Start Restore**.

Restore reads one Markdown file at a time. If your export was split, run it once per part into the
same target folder.

## Output format

`````markdown
# Context Export
Project: /path/to/project
Mode: imports
Files: 9
main.py — 237 bytes
core/tracer.py — 5519 bytes
...

# main.py
````
import sys
...
````
# core/tracer.py
````
import ast
...
````
`````

Notes:

- The code fence is **four** backticks, not three. That way exported Markdown files containing
  ordinary triple-backtick code blocks do not break the parser.
- Every file section is a level-1 heading holding the path relative to the project root. The header
  block (`# Context Export`) is explicitly skipped by the parser.
- Oversized modules are preceded by a `> [WARNING]:` line, which the parser also skips.

## Configuration

Settings live in `config.ini`, created automatically on first launch next to the project root (or
next to the executable in a PyInstaller build). See [`config.ini.example`](config.ini.example) for a
documented template.

| Key | Default | Editable in GUI | Meaning |
| --- | --- | --- | --- |
| `extensions` | `.py,.json,.txt,.yaml,.yml,.sh,.ini` | yes | Extensions collected in `all` mode |
| `include_md` | `0` | yes | Also include `.md` files |
| `chunk_size_units` | `8` | yes | Part size in units of 4096 bytes (8 → 32 KiB) |
| `create_init_files` | `0` | yes | Create `__init__.py` on restore |
| `max_file_size_kb` | `1024` | no, file only | Per-file soft limit; oversized files are still exported in full |
| `last_projects` | empty | managed by GUI | Up to 5 recent source folders |

## Project structure

```
ContextExporter/
├── .github/workflows/
│   └── build-windows.yml       # CI: PyInstaller build, release asset upload
├── docs/
│   └── screenshot.png          # README screenshot
├── packaging/
│   └── file_version_info.txt   # Windows version resource (icon.ico optional)
├── ContextExporter.spec        # PyInstaller build recipe
├── main.py                     # entry point: QApplication bootstrap
├── ui/
│   └── main_window.py          # PySide6 window, all widgets and signal wiring
├── worker/
│   └── generator_worker.py     # QObject worker running export/restore off the GUI thread
├── core/
│   ├── tracer.py               # ImportTracer: ast-based import graph walk + exclusion list
│   ├── scanner.py              # extension-based recursive scan ("all" mode)
│   ├── io_utils.py             # tolerant file reading, file tree rendering
│   ├── exporter.py             # write_output / split_and_write (module-boundary splitting)
│   └── restorer.py             # parse_markdown / restore_single_file
├── config/
│   └── config_manager.py       # config.ini defaults, read/write helpers
├── requirements.txt
├── pyproject.toml
├── config.ini.example
├── CHANGELOG.md
└── LICENSE
```

## How it works

**Import tracing.** `ImportTracer` keeps a stack seeded with the entry point. For each file it parses
the AST and walks every `Import` / `ImportFrom` node. A candidate module name is turned into a path
relative to the project root (or, for relative imports, relative to the current file's package),
then checked as `<name>.py` or `<name>/__init__.py`. Every resolved path is verified to be inside the
project root before it is queued, so third-party packages, the stdlib and anything outside the tree
are naturally ignored. `from pkg import mod` also probes `pkg/mod.py`, which makes namespace packages
without `__init__.py` work.

**Splitting.** `split_and_write` receives the rendered per-file blocks and streams them into parts.
Three cases: the block fits (append), the block does not fit in the current part (close it, open the
next one with a fresh preamble), or the block alone exceeds the limit (flush the current part, then
emit the module whole with a warning). Because splitting only happens between blocks, restoring never
sees a half file.

**Threading.** Export and restore run in a `GeneratorWorker` moved onto a `QThread`. Cancellation
uses a plain `threading.Event` rather than a Qt slot, so the flag is visible to the worker
immediately instead of waiting in the worker thread's event loop. The window tears the thread down
deterministically (`quit` → `wait(5000)` → `terminate`) and refuses to start a second run while one
is in flight.

## Building a standalone executable

The build is described by [`ContextExporter.spec`](ContextExporter.spec): one file, no console window,
with the unused Qt stacks (QML, WebEngine, multimedia, 3D, SQL…) excluded to keep the bundle small.
`config_manager` handles the frozen case (`sys.frozen`) and resolves `config.ini` next to the
executable, so a one-file build keeps its settings instead of losing them in the temporary
extraction directory.

```bash
pip install "pyinstaller>=6.0"
pyinstaller --noconfirm --clean ContextExporter.spec
```

The result is `dist/ContextExporter.exe` on Windows (`dist/ContextExporter` elsewhere). On Windows the
binary also carries a version resource from [`packaging/file_version_info.txt`](packaging/file_version_info.txt);
drop an `.ico` at `packaging/icon.ico` and the spec picks it up automatically.

Builds must run on the target OS — PyInstaller does not cross-compile. CI does this for Windows:
[`.github/workflows/build-windows.yml`](.github/workflows/build-windows.yml) builds on
`windows-latest`, sanity-checks the output, and on a `v*` tag attaches `ContextExporter.exe`, a zip
bundle and `SHA256SUMS.txt` to the matching release. You can also trigger it manually from the
Actions tab to get the binary as a build artifact.

## Limitations

- Dynamic imports (`importlib.import_module`, `__import__` with computed names) are invisible to the
  AST tracer — those modules will not be collected in `imports` mode.
- `imports` mode collects `.py` files only (plus `.md` if the option is enabled); data files pulled in
  at runtime are not tracked. Use `all` mode when you need them.
- Restore handles one Markdown file per run; multi-part exports need one run per part.
- Files are treated as text. Binary content is not supported and will come back as
  `[Unable to read file]`.

## License

[MIT](LICENSE) © Yuri Gancharonok
