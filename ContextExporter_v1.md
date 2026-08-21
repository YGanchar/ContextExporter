# Context Export
Project: /home/yuri/projects/ContextExporter
Mode: imports
Files: 8
main.py — 237 bytes
ui/main_window.py — 10227 bytes
config/config_manager.py — 2105 bytes
worker/generator_worker.py — 2570 bytes
core/tracer.py — 3489 bytes
core/scanner.py — 546 bytes
core/io_utils.py — 1109 bytes
core/exporter.py — 3644 bytes

# main.py
```
import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import ContextExporterApp

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ContextExporterApp()
    window.show()
    sys.exit(app.exec())
```

# ui/main_window.py
```
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox, QFileDialog, QMessageBox, QProgressBar, QTextEdit, QSpinBox, QGroupBox)
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from pathlib import Path
from config.config_manager import ConfigManager
from worker.generator_worker import GeneratorWorker
import os

class ContextExporterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Context Exporter")
        self.config = ConfigManager()
        self.setAcceptDrops(True)
        self.worker_thread = None
        self.worker = None
        self._setup_ui()
        self._load_settings()
        self._load_recent()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Project
        proj_group = QGroupBox("Project")
        proj_layout = QVBoxLayout(proj_group)
        h = QHBoxLayout()
        h.addWidget(QLabel("Folder:"))
        self.project_edit = QLineEdit()
        h.addWidget(self.project_edit)
        btn_proj = QPushButton("Browse")
        btn_proj.clicked.connect(self.browse_project)
        h.addWidget(btn_proj)
        proj_layout.addLayout(h)
        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Recent:"))
        self.recent_combo = QComboBox()
        self.recent_combo.currentIndexChanged.connect(self.on_recent_selected)
        h2.addWidget(self.recent_combo)
        proj_layout.addLayout(h2)
        main_layout.addWidget(proj_group)

        # Entry
        entry_group = QGroupBox("Entry point")
        entry_layout = QVBoxLayout(entry_group)
        h3 = QHBoxLayout()
        h3.addWidget(QLabel("File (relative):"))
        self.entry_edit = QLineEdit()
        h3.addWidget(self.entry_edit)
        btn_entry = QPushButton("Browse")
        btn_entry.clicked.connect(self.browse_entry)
        h3.addWidget(btn_entry)
        entry_layout.addLayout(h3)
        main_layout.addWidget(entry_group)

        # Output
        out_group = QGroupBox("Output")
        out_layout = QVBoxLayout(out_group)
        h4 = QHBoxLayout()
        h4.addWidget(QLabel("File:"))
        self.output_edit = QLineEdit()
        h4.addWidget(self.output_edit)
        btn_suggest = QPushButton("Suggest")
        btn_suggest.clicked.connect(self.suggest_output)
        h4.addWidget(btn_suggest)
        btn_out = QPushButton("Browse")
        btn_out.clicked.connect(self.browse_output)
        h4.addWidget(btn_out)
        out_layout.addLayout(h4)
        main_layout.addWidget(out_group)

        # Options
        opt_group = QGroupBox("Options")
        opt_layout = QVBoxLayout(opt_group)
        h5 = QHBoxLayout()
        h5.addWidget(QLabel("Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["imports", "all"])
        h5.addWidget(self.mode_combo)
        opt_layout.addLayout(h5)

        h6 = QHBoxLayout()
        self.include_md_check = QCheckBox("Включать md")
        self.include_md_check.stateChanged.connect(self.save_include_md)
        h6.addWidget(self.include_md_check)
        opt_layout.addLayout(h6)

        h7 = QHBoxLayout()
        h7.addWidget(QLabel("Max file size KB:"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(100, 102400)
        self.size_spin.setValue(1024)
        self.size_spin.valueChanged.connect(self.save_max_size)
        h7.addWidget(self.size_spin)
        opt_layout.addLayout(h7)

        h8 = QHBoxLayout()
        h8.addWidget(QLabel("Extensions:"))
        self.ext_edit = QLineEdit()
        h8.addWidget(self.ext_edit)
        btn_save_ext = QPushButton("Save")
        btn_save_ext.clicked.connect(self.save_extensions)
        h8.addWidget(btn_save_ext)
        opt_layout.addLayout(h8)

        main_layout.addWidget(opt_group)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        main_layout.addWidget(self.progress_bar)

        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        main_layout.addWidget(self.log_edit)

        btns = QHBoxLayout()
        self.start_btn = QPushButton("Start")
        self.start_btn.clicked.connect(self.start_generation)
        btns.addWidget(self.start_btn)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_generation)
        self.cancel_btn.setEnabled(False)
        btns.addWidget(self.cancel_btn)
        main_layout.addLayout(btns)

    def _load_settings(self):
        exts = self.config.get_extensions()
        self.ext_edit.setText(",".join(exts))
        self.include_md_check.setChecked(self.config.get_include_md())
        
        self.size_spin.blockSignals(True)
        self.size_spin.setValue(self.config.get_max_file_size())
        self.size_spin.blockSignals(False)

    def _load_recent(self):
        self.recent_combo.clear()
        for p in self.config.get_last_projects():
            self.recent_combo.addItem(p)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.project_edit.setText(path)
            self.config.add_last_project(path)
            self._load_recent()

    def browse_project(self):
        path = QFileDialog.getExistingDirectory(self, "Select Project")
        if path:
            self.project_edit.setText(path)
            self.config.add_last_project(path)
            self._load_recent()

    def browse_entry(self):
        project = self.project_edit.text()
        if not project:
            QMessageBox.warning(self, "Error", "Select project first")
            return
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Entry", project, "Python Files (*.py)")
        if file_path:
            rel = os.path.relpath(file_path, project)
            self.entry_edit.setText(rel)

    def browse_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Output", "", "Markdown (*.md)")
        if path:
            self.output_edit.setText(path)

    def suggest_output(self):
        project = self.project_edit.text()
        if not project:
            QMessageBox.warning(self, "Error", "Select project first")
            return
        proj_name = os.path.basename(project.rstrip(os.sep)) or "project"
        mode = self.mode_combo.currentText()
        suggested = f"{proj_name}_{mode}_context.md"
        out_dir = os.path.dirname(self.output_edit.text()) or os.getcwd()
        suggested_path = os.path.join(out_dir, suggested)
        if not self.output_edit.text():
            self.output_edit.setText(suggested_path)

    def save_extensions(self):
        exts = [e.strip() for e in self.ext_edit.text().split(",") if e.strip()]
        if exts:
            self.config.set_extensions(exts)
        QMessageBox.information(self, "Info", "Extensions saved")

    def save_include_md(self, state):
        self.config.set_include_md(state == 2)
        self.config.save()

    def save_max_size(self, val):
        self.config.set_max_file_size(val)
        
    def on_recent_selected(self, idx):
        if idx >= 0:
            self.project_edit.setText(self.recent_combo.currentText())

    def log(self, msg):
        self.log_edit.append(msg)

    def start_generation(self):
        project = self.project_edit.text().strip()
        if not project or not Path(project).exists():
            QMessageBox.critical(self, "Error", "Project folder invalid")
            return
        output = self.output_edit.text().strip()
        if not output:
            QMessageBox.critical(self, "Error", "Output file not set")
            return
        mode = self.mode_combo.currentText()
        if mode == "imports" and not self.entry_edit.text().strip():
            QMessageBox.critical(self, "Error", "Entry point required for imports mode")
            return

        self.config.set_include_md(self.include_md_check.isChecked())
        self.config.set_max_file_size(self.size_spin.value())
        self.config.save()

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.log_edit.clear()

        self.worker = GeneratorWorker()
        self.worker_thread = QThread()
        self.worker.moveToThread(self.worker_thread)

        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.cancelled.connect(self.on_cancelled)
        self.worker.error.connect(self.on_error)

        self.worker_thread.started.connect(lambda: self.worker.run(
            Path(project),
            self.entry_edit.text().strip(),
            Path(output),
            mode,
            self.size_spin.value() * 1024,
            self.include_md_check.isChecked()
        ))

        self.worker_thread.start()

    def cancel_generation(self):
        if self.worker:
            self.worker.cancel()
        self.cancel_btn.setEnabled(False)

    @Slot(int, str)
    def on_progress(self, percent, msg):
        self.progress_bar.setValue(percent)
        self.log(msg)

    @Slot()
    def on_finished(self):
        self.log("Generation finished")
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.worker_thread.quit()
        self.worker_thread.wait()

    @Slot()
    def on_cancelled(self):
        self.log("Generation cancelled")
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.worker_thread.quit()
        self.worker_thread.wait()

    @Slot(str)
    def on_error(self, msg):
        QMessageBox.critical(self, "Error", msg)
        self.log(f"Error: {msg}")
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()
```

# config/config_manager.py
```
import configparser
from pathlib import Path
from typing import List

CONFIG_PATH = Path(__file__).parent.parent / 'config.ini'

DEFAULTS = {
    'extensions': ['.py', '.json', '.txt', '.yaml', '.yml', '.sh', '.ini'],
    'include_md': False,
    'max_file_size_kb': 1024,
}

class ConfigManager:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if CONFIG_PATH.exists():
            self.config.read(CONFIG_PATH)
        if 'App' not in self.config:
            self.config['App'] = {}

    def save(self):
        with open(CONFIG_PATH, 'w') as f:
            self.config.write(f)

    def get_extensions(self) -> List[str]:
        ext = self.config.get('App', 'extensions', fallback=','.join(DEFAULTS['extensions']))
        return [e.strip() for e in ext.split(',') if e.strip()]

    def set_extensions(self, exts: List[str]):
        self.config['App']['extensions'] = ','.join(exts)
        self.save()

    def get_include_md(self) -> bool:
        try:
            return self.config.getboolean('App', 'include_md', fallback=DEFAULTS['include_md'])
        except Exception:
            return DEFAULTS['include_md']

    def set_include_md(self, val: bool):
        self.config['App']['include_md'] = str(int(bool(val)))
        self.save()

    def get_last_projects(self) -> List[str]:
        raw = self.config.get('App', 'last_projects', fallback='')
        return [p for p in raw.split(';') if p]

    def add_last_project(self, path: str):
        projects = self.get_last_projects()
        if path in projects:
            projects.remove(path)
        projects.insert(0, path)
        projects = projects[:5]
        self.config['App']['last_projects'] = ';'.join(projects)
        self.save()

    def get_max_file_size(self) -> int:
        try:
            return self.config.getint('App', 'max_file_size_kb', fallback=DEFAULTS['max_file_size_kb'])
        except Exception:
            return DEFAULTS['max_file_size_kb']

    def set_max_file_size(self, val: int):
        self.config['App']['max_file_size_kb'] = str(int(val))
        self.save()
```

# worker/generator_worker.py
```
from PySide6.QtCore import QObject, Signal, Slot
from pathlib import Path
from core.tracer import ImportTracer
from core.scanner import scan_all_files
from core.io_utils import build_tree_from_files, build_markdown_from_files, _read_file_content
from core.exporter import write_output, split_and_write

class GeneratorWorker(QObject):
    progress = Signal(int, str)
    finished = Signal()
    cancelled = Signal()
    error = Signal(str)

    def __init__(self):
        super().__init__()
        self._cancelled = False

    @Slot()
    def cancel(self):
        self._cancelled = True

    @Slot()
    def run(self, project_path: Path, entry_point: str, output_path: Path, mode: str, max_size:int, include_md: bool):
        try:
            self._cancelled = False
            root = Path(project_path).resolve()
            if not root.exists():
                self.error.emit("Project path does not exist")
                return
            if mode == 'imports':
                tracer = ImportTracer(root, entry_point)
                files = tracer.trace()
            else:
                from config.config_manager import ConfigManager
                cfg = ConfigManager()
                extensions = cfg.get_extensions()
                if include_md and '.md' not in extensions:
                    extensions = extensions + ['.md']
                files = scan_all_files(root, extensions)
            total = len(files)
            self.progress.emit(0, f"Found {total} files")
            parts = []
            for i, f in enumerate(files, 1):
                if self._cancelled:
                    self.cancelled.emit()
                    return
                percent = int(i / total * 100) if total > 0 else 100
                self.progress.emit(percent, f"Processing {f.name}")
                content = _read_file_content(f, max_size)
                rel = f.relative_to(root)
                parts.append(f"# {rel}\n```\n{content}\n```\n")
            
            header = f"# Context Export\nProject: {root}\nMode: {mode}\nFiles: {len(files)}"
            tree = build_tree_from_files(files, root)
            
            # Вызываем умное деление, передавая размер в байтах
            parts_count = split_and_write(output_path, header, tree, parts, max_size)
            
            if parts_count > 1:
                self.progress.emit(100, f"Content was split into {parts_count} parts.")
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))

```

# core/tracer.py
```
import ast
from pathlib import Path

ALWAYS_EXCLUDE = {
    '.git', '__pycache__', 'build', 'dist', '.venv', 'venv',
    'node_modules', '.idea', '.vscode', '.pytest_cache', '.mypy_cache',
    '.env', '.archivist.env', '.env.local', '.DS_Store', 'archivist.log'
}

class ImportTracer:
    def __init__(self, root_path: Path, entry_point: str):
        self.root_path = root_path.resolve()
        self.entry_point = entry_point
        self.visited = set()
        self.stack = []
        entry_path = (self.root_path / entry_point).resolve()
        if entry_path.exists():
            self.stack.append(entry_path)

    def _inside_root(self, p: Path) -> bool:
        try:
            p_res = Path(p).resolve()
            p_res.relative_to(self.root_path)
            return True
        except Exception:
            return False

    def _check_path(self, mod_path: Path) -> Path | None:
        candidate = mod_path.with_suffix('.py')
        if candidate.exists():
            cand_res = candidate.resolve()
            if self._inside_root(cand_res):
                return cand_res
        init_path = mod_path / '__init__.py'
        if init_path.exists():
            init_res = init_path.resolve()
            if self._inside_root(init_res):
                return init_res
        return None

    def trace(self) -> list[Path]:
        order = []
        while self.stack:
            current_file = self.stack.pop()
            if current_file in self.visited or not current_file.exists() or current_file.suffix != '.py':
                continue
            if any(part in ALWAYS_EXCLUDE for part in current_file.parts):
                continue
            self.visited.add(current_file)
            order.append(current_file)
            try:
                with open(current_file, 'r', encoding='utf-8') as f:
                    tree = ast.parse(f.read(), filename=str(current_file))
            except Exception:
                continue
            new_files = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        mod_name = alias.name
                        if mod_name.startswith('.'):
                            continue
                        mod_path = self.root_path.joinpath(*mod_name.split('.'))
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
                elif isinstance(node, ast.ImportFrom):
                    mod_name = node.module or ''
                    if not mod_name:
                        continue
                    if node.level > 0:
                        base_dir = current_file.parent
                        for _ in range(node.level - 1):
                            base_dir = base_dir.parent
                        mod_path = base_dir.joinpath(*mod_name.split('.') if mod_name else [])
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
                    else:
                        mod_path = self.root_path.joinpath(*mod_name.split('.'))
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
            for res in reversed(new_files):
                if res not in self.visited:
                    self.stack.append(res)
        return order

```

# core/scanner.py
```
from pathlib import Path
from .tracer import ALWAYS_EXCLUDE

def scan_all_files(root_path: Path, extensions=None):
    if extensions is None:
        extensions = ['.py', '.json', '.md', '.txt', '.yaml', '.yml', '.sh', '.ini']
    found_files = []
    for path in root_path.rglob('*'):
        if not path.is_file():
            continue
        if any(part in ALWAYS_EXCLUDE for part in path.parts):
            continue
        if path.suffix.lower() in extensions:
            found_files.append(path.resolve())
    return sorted(found_files)

```

# core/io_utils.py
```
from pathlib import Path
from typing import List

def _read_file_content(path: Path, max_size: int = 1024*1024) -> str:
    try:
        size = path.stat().st_size
        if size > max_size:
            return f"[File too large: {size} bytes, skipped]"
        encodings = ['utf-8', 'utf-8-sig', 'latin-1']
        for enc in encodings:
            try:
                with open(path, 'r', encoding=enc) as f:
                    return f.read()
            except Exception:
                continue
        return "[Unable to read file]"
    except Exception:
        return "[Unable to read file]"

def build_tree_from_files(files: List[Path], root_path: Path) -> str:
    lines = []
    for f in files:
        rel = f.relative_to(root_path)
        lines.append(f"{rel} — {f.stat().st_size} bytes")
    return "\n".join(lines)

def build_markdown_from_files(files: List[Path], root_path: Path) -> str:
    parts = []
    for f in files:
        rel = f.relative_to(root_path)
        content = _read_file_content(f)
        parts.append(f"# {rel}\n```\n{content}\n```\n")
    return "\n".join(parts)

```

# core/exporter.py
```
from pathlib import Path
from typing import List

def write_output(output_path: Path, header: str, tree: str, content: str):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(header + "\n")
        f.write(tree + "\n\n")
        f.write(content)

def split_and_write(output_path: Path, header: str, tree: str, parts: List[str], max_size: int = 5*1024*1024) -> int:
    """
    Умное деление на части по границам модулей.
    Возвращает количество созданных частей.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base = output_path.stem
    ext = output_path.suffix
    dir_path = output_path.parent
    
    # Заголовок и дерево файлов будут записаны в начале каждой части
    preamble = f"{header}\n{tree}\n\n"
    preamble_size = len(preamble.encode('utf-8'))
    
    part_num = 1
    
    def get_part_path(num: int) -> Path:
        if num == 1:
            return output_path
        return dir_path / f"{base}_part{num}{ext}"
            
    current_path = get_part_path(part_num)
    current_file = open(current_path, 'w', encoding='utf-8')
    current_file.write(preamble)
    current_size = preamble_size
    
    try:
        for block in parts:
            block_size = len(block.encode('utf-8'))
            
            # Случай 1: Модуль сам по себе больше лимита (даже без заголовка)
            if block_size > max_size:
                # Если в текущем файле уже есть модули, закрываем его и открываем новый
                if current_size > preamble_size:
                    current_file.close()
                    part_num += 1
                    current_path = get_part_path(part_num)
                    current_file = open(current_path, 'w', encoding='utf-8')
                    current_file.write(preamble)
                    current_size = preamble_size
                    
                # Пишем предупреждение и сам модуль целиком
                warning = f"> [WARNING]: The following module exceeds the max size limit ({block_size} > {max_size} bytes) and is output entirely.\n\n"
                current_file.write(warning)
                current_file.write(block)
                current_size += len(warning.encode('utf-8')) + block_size
                
            # Случай 2: Модуль влезает, но не остается места в текущем файле
            elif current_size + block_size > max_size:
                # Закрываем текущий файл и начинаем новый
                current_file.close()
                part_num += 1
                current_path = get_part_path(part_num)
                current_file = open(current_path, 'w', encoding='utf-8')
                current_file.write(preamble)
                current_size = preamble_size
                
                # Пишем модуль в новый файл
                current_file.write(block)
                current_size += block_size
                
            # Случай 3: Модуль нормально влезает в текущий файл
            else:
                current_file.write(block)
                current_size += block_size
                
    finally:
        if not current_file.closed:
            current_file.close()
            
    return part_num
```
