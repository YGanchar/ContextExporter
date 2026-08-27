# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/YGanchar/ContextExporter/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/YGanchar/ContextExporter/releases/tag/v1.1.0
[1.0.0]: https://github.com/YGanchar/ContextExporter/releases/tag/v1.0.0
