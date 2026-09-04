# Context Exporter

A PySide6 desktop utility for exporting Python project contexts into structured Markdown files, and restoring them back.

Designed primarily for preparing precise, size-controlled context for **local LLMs** (like `llama.cpp`), as well as for code archiving, backups, and project migration.

## Why this tool

There are already popular tools for packing a repository into an AI-friendly file (Repomix and similar). Context Exporter is not trying to replace them — it's built for a narrower, different workflow:

- **Round-trip, not one-way.** Most packers only go from code to text. Context Exporter can also go back: take the Markdown a local model produced (edits, refactors, new files) and restore it into a real file tree, respecting the original project layout.
- **Sized for local, small-context models.** Instead of thinking in tokens for a cloud model with a huge context window, chunk size is set directly in bytes (in steps of 4096) to match the practical context window of a locally hosted model — so a single exported part reliably fits what your local `llama-server` can actually process.
- **A GUI, not another CLI.** Drag & drop a project folder, pick an entry point, click a button. No flags to memorize.

If you need broad ecosystem support, token-aware packing for cloud models, or CI/CD automation, tools like Repomix are a better fit. If you're iterating locally with a small-context model and want to send code out and bring edits back, this tool is built exactly for that loop.

## Key Features

- **Smart Context Extraction:**
  - **AST Import Tracing:** Follows the dependency graph from a specified entry point using Python's `ast` module. Extracts only the necessary local modules, ignoring third-party libraries and standard library.
  - **Extension Scanning:** Recursively collects files by specified extensions, with directory pruning for performance on large trees.
- **Context-Window-Aware Chunking:** Automatically splits large exports into multiple Markdown files sized for a local LLM's context window, without breaking module boundaries. Each chunk retains the project file tree and header for standalone readability.
- **Bidirectional Workflow:** Restore the exact file structure and content from the generated Markdown, with an option to recursively generate `__init__.py` files. Multi-part exports are restored automatically: specify the first file (`ctx.md`) and all parts (`ctx_part2.md`, `ctx_part3.md`, ...) are picked up.
- **Persistent Configuration:** GUI with Drag & Drop, recent projects history, and settings saved in `config.ini` (in the user config directory for packaged builds, in the project root for dev mode).
- **CLI:** A command-line interface mirrors the GUI for scripting and CI/CD: `contextexporter export` and `contextexporter restore`.

## Requirements

- Python 3.10+
- PySide6

## Installation

```bash
git clone https://github.com/YGanchar/ContextExporter
cd ContextExporter
python3 -m venv .venv          # On Windows: python -m venv .venv
source .venv/bin/activate      # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### GUI

Launch the application:

```bash
python3 main.py    # On Windows: python main.py
```

**Export Workflow:**

1. Select the Source Folder (your project root) — drag & drop or Browse.
2. Choose the Scan Mode: `imports` (requires an Entry point file) or `all`.
3. Specify the Output File (Markdown) — use **Suggest** for an auto-generated name.
4. Adjust options: include `.md` files, set the chunk size (×4096 bytes) to match your local model's context window, configure extensions.
5. Click **Start Export**.

**Restore Workflow:**

1. Switch the operation mode to Restore.
2. Select the Target Folder and the Input Markdown file (the first part, e.g. `ctx.md` — all subsequent parts are found automatically).
3. (Optional) Enable recursive `__init__.py` creation.
4. Click **Start Restore**.

### CLI

```bash
# Export (all mode)
python -m cli.cli export -p /path/to/project -o /path/to/output.md

# Export (imports mode)
python -m cli.cli export -p /path/to/project -o /path/to/output.md --mode imports --entry main.py

# Restore (multi-part: specify the first file, rest are found automatically)
python -m cli.cli restore -i /path/to/output.md -p /path/to/restore_dir

# Options: --include-md, --ext ".py,.json", --chunk 8, --max-size 1048576, --create-init

# Whole-project archive: pinned extension set from config + extensionless
# extra_files, exported as a single Markdown file by default
python -m cli.cli export -p /path/to/project -o /path/to/archive.md --archive
```

## Configuration

Settings are stored in `config.ini` and persist across sessions.

| Environment | Config location |
|---|---|
| Dev mode (`python main.py`) | `<project_root>/config.ini` |
| Packaged build (Linux) | `~/.config/ContextExporter/config.ini` (respects `XDG_CONFIG_HOME`) |
| Packaged build (Windows) | `%APPDATA%/ContextExporter/config.ini` |

On first launch of a packaged build, an existing `config.ini` next to the executable is migrated automatically.

| Key | Description | Default |
|---|---|---|
| `extensions` | Comma-separated list of file extensions to scan in `all` mode. | `.py,.json,.txt,.yaml,.yml,.sh,.ini` |
| `include_md` | Include `.md` files in the export (works in both modes). | `False` |
| `chunk_size_units` | Size of one exported Markdown part, in units of 4096 bytes — set from the main screen. | `8` (32768 bytes) |
| `max_file_size_kb` | Maximum size of a single file in KB. Advanced setting — edit `config.ini` directly, not exposed in the GUI. | `1024` |
| `archive_extensions` | Pinned extension set used by `contextexporter export --archive` instead of `extensions`. Advanced setting. | `.py,.json,.txt,.yaml,.yml,.sh,.ini,.md,.service,.spec` |
| `extra_files` | Extensionless files (`.gitignore`, `Makefile`, …) added to `--archive` exports — the extension scanner cannot see them. Project-specific; edit `config.ini` directly. | *(empty)* |
| `create_init_files` | Recursively create empty `__init__.py` files during Restore. | `False` |
| `last_projects` | History of recently opened project paths (managed automatically). | `-` |

## How It Works (Under the Hood)

### AST Import Tracing

Instead of blindly dumping all `.py` files, the `ImportTracer` parses the syntax tree of the entry point and resolves absolute and relative imports. It strictly filters paths to ensure they belong to the project root and ignores directories listed in `ALWAYS_EXCLUDE` (e.g., `.venv`, `__pycache__`, `.git`). This results in a minimal, highly relevant context for LLMs.

### Smart Splitting (`split_and_write`)

When the total context exceeds the configured chunk size, the exporter splits the output into parts (e.g., `ctx.md`, `ctx_part2.md`, `ctx_part3.md`).

- Splitting occurs strictly at module boundaries.
- The preamble (header + file tree) is duplicated in every part.
- If a single module exceeds the limit, it is written entirely with a warning, preventing data loss.

### Multi-Part Restore

During restore, `collect_part_files()` detects all parts by the naming convention (`base.md`, `base_part2.md`, ...). All parts are read, parsed, and merged before writing files to the target directory. Specify only the first file — the rest are found automatically.

## Limitations

- **Dynamic Imports:** `ImportTracer` does not process dynamic imports (e.g., `importlib.import_module`, string concatenation in `__import__`).
- **Complex Relative Imports:** Relative imports with a level > 1 are handled via a simplified heuristic.
- **Encoding:** File reading attempts `utf-8`, `utf-8-sig`, and `latin-1`. Binary files or unusual encodings may fail to read.

## Security & Safety

- **Path Traversal Protection:** During restore, file paths are validated via `Path.relative_to` to prevent writing outside the target directory.
- **No Secrets:** Ensure you do not export files containing API keys or sensitive credentials.
- **Overwrite Warning:** The restore operation will overwrite existing files without confirmation.

## License

Distributed under the MIT License. See `LICENSE` for more information.

## Authors / Contributors

This project was created in a co-creative process between a human architect and artificial intelligence.
(See the commit history for the individual contributions.)
