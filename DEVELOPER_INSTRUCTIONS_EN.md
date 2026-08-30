# Context Exporter — Developer Instructions

## Overview
Context Exporter is a PySide6 GUI + CLI utility for exporting Python project structure to Markdown and restoring it back. Supports two file collection modes: by import graph and by extensions. Export splits large output into parts, preserves file tree and supports cancellation via QThread.

## Project Structure
```
ContextExporter/
├─ main.py                     # GUI entry point
├─ config.ini                  # User settings
├─ requirements.txt
├─ ContextExporter.spec        # PyInstaller spec
├─ cli/
│  └─ cli.py                   # Console interface
├─ ui/
│  └─ main_window.py           # Main PySide6 window, UI logic, worker orchestration
├─ core/
│  ├─ tracer.py                # ImportTracer — import walk via AST
│  ├─ scanner.py               # scan_all_files — search by extensions
│  ├─ exporter.py              # write_output, split_and_write — writing and splitting
│  ├─ io_utils.py              # _read_file_content, build_tree_from_files
│  ├─ restorer.py              # parse_markdown, restore_single_file
│  └─ __init__.py
├─ config/
│  └─ config_manager.py        # Read/write config.ini, defaults
├─ worker/
│  └─ generator_worker.py      # QObject worker for Export/Restore in separate thread
└─ tests/
   └─ test_tracer.py
```

## Architecture

### UI layer
`ui/main_window.py` — `ContextExporterApp(QMainWindow)`
- Contains all widgets, mode management Export/Restore
- Saves settings to `ConfigManager`
- Starts `GeneratorWorker` in `QThread`, connects signals progress/finished/error/cancelled
- Drag&Drop for folder, recent projects history

### Worker
`worker/generator_worker.py` — `GeneratorWorker(QObject)`
- Does not block UI, runs in separate thread
- `_run_export` — collects files via `ImportTracer` or `scan_all_files`, reads content via `io_utils._read_file to _read_file_content`, builds parts and writes via `exporter.split_and_write`
- `_run_restore` — reads Markdown, parses via `restorer.parse_markdown`, restores files via `restore_single_file`

### Core

**tracer.py**
- `ImportTracer(root_path, entry_point)` builds import walk stack
- Uses `ast` to parse Python files
- Supports relative imports with level > 0
- `ALWAYS_EXCLUDE` — list of folders to exclude: `.git`, `__pycache__`, `build`, `.venv`, `node_modules`, `.idea`, `.vscode` etc.

**scanner.py**
- `scan_all_files(root, extensions)` — recursive `rglob` walk, filters by `ALWAYS_EXCLUDE` and extensions

**io_utils.py**
- `_read_file_content(path, max_size)` — reads file trying encodings utf-8, utf-8-sig, latin-1, skips files larger than limit
- `build_tree_from_files` — builds list of relative paths with sizes

**exporter.py**
- `split_and_write` — smart split into parts on module boundaries, saves preamble with header and tree in each part
- If module larger than `max_size`, warning is written and module is output whole
- Part 1 overwrites original path, subsequent — `*_partN.md`

**restorer.py**
- `parse_markdown` — parses blocks `# relative/path` + ``` ... ```
- Skips `Context Export` header
- `restore_single_file` — creates directories, validates path stays inside target folder, with `create_init=True` creates empty `__init__.py` up the tree for `.py` files

### Config
`config/config_manager.py` — `ConfigManager`
- Stores settings in `config.ini` in project root
- Keys: `extensions`, `include_md`, `max_file_size_kb`, `create_init_files`, `last_projects`
- Get/set methods for each parameter, save to file

## Dependencies
`requirements.txt`:
- PySide6 6.11.2 + Addons + Essentials
- shiboken6
- pyinstaller, pyinstaller-hooks-contrib, altgraph, packaging
- setuptools

Virtual environment `.venv` is already in repository.

## Development run
```bash
source .venv/bin/activate
python main.py
```
For CLI:
```bash
python -m ContextExporter.cli.cli --project /path --output out.md --mode all
```

## Tests
`tests/test_tracer.py` — simple import chain test `a.py -> b.py`. Run manually:
```bash
python tests/test_tracer.py
```

## Building
Ready binaries are built by the `build.sh` script (repo root, `.venv` already set up):
```bash
./build.sh            # GUI -> dist/ContextExporter  and  CLI -> dist/ContextExporter-cli
./build.sh gui        # GUI only
./build.sh cli        # CLI only
./build.sh clean      # remove build/ and dist/
```
Under the hood it runs `pyinstaller <spec> --clean`. Specs: `ContextExporter.spec` (GUI, `--noconsole`) and `ContextExporter-cli.spec` (CLI, `console=True`).

## Conventions and notes
- All paths normalized via `Path.resolve()`
- `ALWAYS_EXCLUDE` applied in both tracer and scanner
- Export in `imports` mode requires `entry_point`, otherwise error
- `max_file_size` passed in bytes to worker, stored in KB in UI
- On restore file path validated via `Path.relative_to` to protect against `..`
- `create_init_files` used only on restore and creates `__init__.py` only if file does not exist
- UI has Russian labels for checkboxes, rest identifiers in English

## Extension
- Add new extensions — via `ConfigManager.set_extensions`
- Add new filters — edit `ALWAYS_EXCLUDE`
- Support other languages — extend `ImportTracer` or add separate tracers
- Improve Markdown parsing — `restorer.parse_markdown` is simple now, can add stricter validation

## Known issues
- `ImportTracer` does not handle dynamic imports via `importlib.import_module`
- Relative imports with level >1 implemented simplified
- `split_and_write` counts size in UTF-8 bytes, may be inaccurate with different encodings
- `--ext` in CLI replaces config extensions (comma-separated: `--ext .py,.md`), it does not add to them

## Security
- Do not commit `config.ini` with paths to real projects
- Do not run restore into system folders
- When using PyInstaller use `qt_hook.py` for correct Qt plugins copy

## Authors / Contributors
Project was created in a co-creative process of human and artificial intelligence.
See `AUTHORS.md` for details.

## License
Distributed under MIT License. See `LICENSE` file. Copyright notice is preserved.
