# Context Exporter / Importer — User Instructions

## Purpose
Context Exporter is a PySide6 desktop application for exporting a project context into a single Markdown file and restoring files from that Markdown. It is intended for backup, transferring code to LLMs, archiving and restoring project structure.

## Main Features
- **Export** — collect project files into one Markdown with a table of contents and contents.
- **Restore** — restore files from Markdown into a target folder.
- Two scan modes:
  - `imports` — traverse Python import graph from a given entry point.
  - `all` — collect files by extensions.
- Export settings: extensions, max file size, include Markdown, create `__init__.py` on restore.
- Large output is split into parts preserving module boundaries.
- Drag & Drop folder, recent projects history, output filename suggestion.

## Requirements
- Python 3.10+ recommended
- PySide6, PyInstaller
- Virtual environment `.venv` is already prepared in the repository

## Running
```bash
source .venv/bin/activate
python main.py
```
Or use the built binary `ContextExporter` after building.

## GUI Usage

### 1. Choose mode
At the top select **Export** or **Restore**.

### Export
1. **Source Folder (Project)** — select project folder via Browse or drag folder into window.
2. **Entry point** — for `imports` mode specify relative path to entry file, e.g. `main.py`. Not needed for `all` mode.
3. **Output File (Markdown)** — specify where to save `.md`. *Suggest* button proposes a name based on project name and mode.
4. **Options**
   - **Scan Mode**: `imports` or `all`
   - **Include md** — add `.md` to export
   - **Max file size KB** — files larger than limit are marked `[File too large]`
   - **Extensions** — comma separated list. Save with *Save* button
5. Click **Start Export**. Progress is shown in log. For large output file may be split into `_partN.md`.

### Restore
1. **Target Folder (Restore Dir)** — folder where files will be restored.
2. **Input File (Markdown)** — select previously exported `.md`.
3. **Restore Options** — *Create __init__.py in folders* — when enabled empty `__init__.py` will be created for restored `.py` modules.
4. Click **Start Restore**. Files will be created by relative paths from Markdown.

## Application Settings
Stored in `config.ini` in project root:
- `extensions` — extensions for scanning
- `include_md` — include Markdown
- `max_file_size_ke` — file size limit
- `create_init_files` — create `__init__.py` on restore
- `last_projects` — recent folders history

Changes are saved automatically on Save click or at operation start.

## Markdown Format
File starts with header:
```
# Context Export
Project: /path/to/project
Mode: imports / all
Files: N
```
Then file list with sizes, then for each file:
```
# relative/path/to/file.py
```
```python
... contents ...
```
On restore blocks `# path` + ``` ... ``` are parsed.

## Limitations and Safety
- Do not store secrets in exported files.
- Restore will overwrite existing files without confirmation.
- File path on restore is validated to stay inside target folder.
- Files larger than `max_size` are not read fully, placeholder is written.

## CLI
For automation there is a console interface:
```bash
python -m ContextExporter.cli.cli --project /path/to/project --entry main.py --output out.md --mode imports
```
Parameters:
- `--project` — required
- `--entry` — entry point for imports mode
- `--output` — output file
- `--mode` — `imports` or `all`

## Building
One-file build:
```bash
source .venv/bin/activate
pyinstaller --onefile --noconsole --name ContextExporter main.py
```
`ContextExporter.spec` contains example configuration.

## Authors / Contributors
The project was created in a co-creative process of human and artificial intelligence.
See `AUTHORS.md` for the detailed list of participants.

## Support
Project is distributed under MIT License. See `LICENSE` file.
