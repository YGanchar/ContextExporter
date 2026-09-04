# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.1.0] - 2026-09-04

### Fixed

- **Export format is now collision-proof.** Each file is written as a length-prefixed block: a
  first-level header `# {rel_path}`, then a line with the content length in code points, then the
  content. The delimiter is a length rather than a string fence, so content containing long runs of
  backticks (or any other delimiter) no longer truncates, duplicates, or loses files on restore.
- **Backward compatibility retained:** existing exports using the old fence-based format are still
  read.
- **Hidden environment directories are now excluded from scans.** `.verify-venv`, `.tox`,
  `.ruff_cache`, `.eggs`, `.hg`, `.svn` joined `ALWAYS_EXCLUDE` — previously an `all`-mode export
  of a project with a `.verify-venv` pulled in hundreds of site-packages files (876 files /
  116 MB instead of ~23 project files in a real case).
- `pyproject.toml` now declares the `contextexporter` console script (the CLI previously existed
  only as `python -m cli.cli`), and the package version follows the changelog again (2.1.0).

### Added

- **CLI `--archive` flag:** whole-project export using a pinned extension set (`archive_extensions`)
  plus extensionless files (`extra_files`) from `config.ini`, written as a single Markdown part by
  default. An explicit `--ext` overrides the pinned extension set; an explicit `--chunk` overrides
  the single-part behavior.

## [2.0.0] - 2026-08-30

Automatic multi-part restore, a CLI interface, and a user config directory for packaged builds.

### Added

- **Multi-part restore:** `collect_part_files()` in `core/restorer.py` finds all parts
  (`ctx.md`, `ctx_part2.md`, `ctx_part3.md`, …) by naming convention. Both the GUI worker and the
  CLI now read and merge all parts automatically — specify only the first file.
- **CLI interface:** `python -m cli.cli export` and `python -m cli.cli restore` mirror the GUI for
  scripting and CI/CD. Supports `--mode`, `--entry`, `--include-md`, `--ext`, `--chunk`,
  `--max-size`, `--create-init`.
- **User config directory for packaged builds:**
  - Linux: `~/.config/ContextExporter/config.ini` (respects `XDG_CONFIG_HOME`)
  - Windows: `%APPDATA%/ContextExporter/config.ini`
  - A legacy `config.ini` next to the executable is migrated automatically on first launch.
  - Dev mode (`python main.py`) still uses `<project_root>/config.ini`.
- **Test suite:** 25 tests covering tracer, exporter, restorer, config manager, and GUI worker
  (happy path, double-start guard, cancel mid-operation).

### Changed

- **Scanner:** replaced `rglob` with `os.walk` + directory pruning — significantly faster on large
  trees. Extension normalization: `py` and `.py` are both accepted.
- **Restorer:** the closing code fence is now optional at end of file, so truncated exports still
  parse. Fixed a double-increment bug that skipped a line after each block.
- **GUI:**
  - `_loading_settings` guard prevents config writes during initial load.
  - `blockSignals` in `_load_recent` prevents spurious `on_recent_selected` calls.
  - `suggest_output` always fills the field (previously only when empty).
  - `save_extensions` shows a warning instead of a false "saved" message when the field is empty.
  - `_cleanup_worker` no longer uses `terminate()`; it uses `wait(2000)` + deferred `deleteLater`
    to avoid blocking the GUI and killing a thread mid-write.
- **Config manager:** `encoding='utf-8'` on read/write; `mkdir` moved from module level to `save()`;
  stderr logging on read/save failures instead of silent `pass`.

### Removed

- **Dead code:** `write_output()` in `core/exporter.py` (never called; `split_and_write` is used
  everywhere).

### Fixed

- Restorer: the line after the closing fence was skipped due to a double `i += 1`.
- GUI: `setChecked`/`setValue` during `_load_settings` triggered config writes before the user made
  any change.

## [1.1.0] - 2026-08-27

Adds a downloadable Windows executable, so the tool no longer requires a Python installation.

### Added

- Prebuilt `ContextExporter.exe` for Windows x64, attached to this release together with a zip
  bundle and `SHA256SUMS.txt`.
- `ContextExporter.spec` — reproducible PyInstaller recipe producing a single windowed executable,
  with unused Qt stacks (QML, WebEngine, multimedia, 3D, SQL, sensors…) excluded from the bundle.
- `packaging/file_version_info.txt` — Windows version resource embedded into the executable; an
  optional `packaging/icon.ico` is picked up automatically when present.
- `.github/workflows/build-windows.yml` — builds the Windows executable on `windows-latest`, verifies
  the output, and on a `v*` tag attaches `ContextExporter.exe`, a zip bundle and `SHA256SUMS.txt` to
  the matching release. Also runnable manually from the Actions tab.
- Screenshot of the main window in the README.
- README section on installing the prebuilt binary, including checksum verification.

### Changed

- Build documentation now describes the spec-driven build instead of a bare `pyinstaller` invocation,
  and notes that PyInstaller cannot cross-compile.

## [1.0.0] - 2026-08-27

First public release.

### Added

- **Export** operation: packs a Python project into LLM-ready Markdown with a header, a file tree,
  and every file inside a fenced block.
  - `imports` scan mode — walks the real import graph from an entry point using `ast`, resolving
    relative imports and namespace packages without `__init__.py`, and keeping only files inside the
    project root.
  - `all` scan mode — recursive scan by file extension.
  - Optional inclusion of `.md` files in either mode.
  - Automatic splitting into self-contained parts on module boundaries, with a configurable chunk
    size in units of 4096 bytes. Oversized modules are emitted whole in a dedicated part with an
    explicit warning instead of being truncated.
  - Always-excluded noise directories (`.git`, `__pycache__`, `build`, `dist`, `.venv`, `venv`,
    `node_modules`, IDE and cache folders).
  - Encoding fallback chain: `utf-8` → `utf-8-sig` → `latin-1`.
- **Restore** operation: parses an exported Markdown document and rebuilds the directory tree in a
  target folder, with optional recursive creation of `__init__.py` and path-traversal protection.
- PySide6 GUI: mode switch, drag & drop source folder, recent-projects list, output filename
  suggestion, progress bar, log pane, and a responsive Cancel button.
- Background worker on a dedicated `QThread` with deterministic teardown and cancellation via a
  plain `threading.Event`, plus a guard against starting a second run while one is in flight.
- Persistent settings in `config.ini`, resolved next to the executable in PyInstaller builds.
- Four-backtick code fences so exported Markdown files containing ordinary triple-backtick blocks do
  not break the parser.

[Unreleased]: https://github.com/YGanchar/ContextExporter/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/YGanchar/ContextExporter/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/YGanchar/ContextExporter/releases/tag/v1.1.0
[1.0.0]: https://github.com/YGanchar/ContextExporter/releases/tag/v1.0.0
