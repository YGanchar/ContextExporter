from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QCheckBox, QFileDialog, QMessageBox,
    QProgressBar, QTextEdit, QSpinBox, QGroupBox,
)
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from pathlib import Path
from config.config_manager import ConfigManager
from worker.generator_worker import GeneratorWorker
import os

class ContextExporterApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Context Exporter / Importer")
        self.resize(720, 760)
        self.config = ConfigManager()
        self.setAcceptDrops(True)
        self.worker_thread = None
        self.worker = None
        self._running = False
        self._loading_settings = False
        self._setup_ui()
        self._load_settings()
        self._load_recent()
        self._update_ui_mode()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Operation Mode
        op_group = QGroupBox("Operation")
        op_layout = QHBoxLayout(op_group)
        op_layout.addWidget(QLabel("Mode:"))
        self.op_combo = QComboBox()
        self.op_combo.addItems(["Export", "Restore"])
        self.op_combo.currentIndexChanged.connect(self._update_ui_mode)
        op_layout.addWidget(self.op_combo)
        op_layout.addStretch()
        main_layout.addWidget(op_group)

        # Project / Target Folder
        self.proj_group = QGroupBox("Source Folder (Project)")
        proj_layout = QVBoxLayout(self.proj_group)
        h = QHBoxLayout()
        h.addWidget(QLabel("Folder:"))
        self.project_edit = QLineEdit()
        h.addWidget(self.project_edit)
        self.btn_proj = QPushButton("Browse")
        self.btn_proj.clicked.connect(self.browse_project)
        h.addWidget(self.btn_proj)
        proj_layout.addLayout(h)
        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Recent:"))
        self.recent_combo = QComboBox()
        self.recent_combo.currentIndexChanged.connect(self.on_recent_selected)
        h2.addWidget(self.recent_combo)
        proj_layout.addLayout(h2)
        main_layout.addWidget(self.proj_group)

        # Entry
        self.entry_group = QGroupBox("Entry point")
        entry_layout = QVBoxLayout(self.entry_group)
        h3 = QHBoxLayout()
        h3.addWidget(QLabel("File (relative):"))
        self.entry_edit = QLineEdit()
        h3.addWidget(self.entry_edit)
        btn_entry = QPushButton("Browse")
        btn_entry.clicked.connect(self.browse_entry)
        h3.addWidget(btn_entry)
        entry_layout.addLayout(h3)
        main_layout.addWidget(self.entry_group)

        # Output / Input MD File
        self.out_group = QGroupBox("Output File (Markdown)")
        out_layout = QVBoxLayout(self.out_group)
        h4 = QHBoxLayout()
        h4.addWidget(QLabel("File:"))
        self.output_edit = QLineEdit()
        h4.addWidget(self.output_edit)
        btn_suggest = QPushButton("Suggest")
        btn_suggest.clicked.connect(self.suggest_output)
        h4.addWidget(btn_suggest)
        self.btn_out = QPushButton("Browse")
        self.btn_out.clicked.connect(self.browse_output)
        h4.addWidget(self.btn_out)
        out_layout.addLayout(h4)
        main_layout.addWidget(self.out_group)

        # Restore Options
        self.restore_opt_group = QGroupBox("Restore Options")
        r_opt_layout = QVBoxLayout(self.restore_opt_group)
        self.create_init_check = QCheckBox("Create __init__.py recursively")
        self.create_init_check.stateChanged.connect(self.save_create_init)
        r_opt_layout.addWidget(self.create_init_check)
        main_layout.addWidget(self.restore_opt_group)

        # Options (Export)
        self.opt_group = QGroupBox("Options")
        opt_layout = QVBoxLayout(self.opt_group)
        h5 = QHBoxLayout()
        h5.addWidget(QLabel("Scan Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["imports", "all"])
        h5.addWidget(self.mode_combo)
        opt_layout.addLayout(h5)

        h6 = QHBoxLayout()
        self.include_md_check = QCheckBox("Include Markdown files")
        self.include_md_check.stateChanged.connect(self.save_include_md)
        h6.addWidget(self.include_md_check)
        opt_layout.addLayout(h6)

        h7 = QHBoxLayout()
        h7.addWidget(QLabel("Chunk size (×4096 B, LLM context):"))
        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(1, 64)
        self.chunk_spin.setValue(8)
        self.chunk_spin.valueChanged.connect(self.save_chunk_size)
        h7.addWidget(self.chunk_spin)
        opt_layout.addLayout(h7)

        h8 = QHBoxLayout()
        h8.addWidget(QLabel("Extensions:"))
        self.ext_edit = QLineEdit()
        h8.addWidget(self.ext_edit)
        btn_save_ext = QPushButton("Save")
        btn_save_ext.clicked.connect(self.save_extensions)
        h8.addWidget(btn_save_ext)
        opt_layout.addLayout(h8)

        main_layout.addWidget(self.opt_group)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        main_layout.addWidget(self.progress_bar)

        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        main_layout.addWidget(self.log_edit)

        btns = QHBoxLayout()
        self.start_btn = QPushButton("Start Export")
        self.start_btn.clicked.connect(self.start_generation)
        btns.addWidget(self.start_btn)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_generation)
        self.cancel_btn.setEnabled(False)
        btns.addWidget(self.cancel_btn)
        main_layout.addLayout(btns)

    def _update_ui_mode(self):
        is_export = self.op_combo.currentText() == "Export"

        self.proj_group.setTitle("Source Folder (Project)" if is_export else "Target Folder (Restore Dir)")
        self.btn_proj.setText("Browse" if is_export else "Browse Dir")

        self.out_group.setTitle("Output File (Markdown)" if is_export else "Input File (Markdown)")
        self.btn_out.setText("Browse")

        self.entry_group.setVisible(is_export)
        self.opt_group.setVisible(is_export)
        self.restore_opt_group.setVisible(not is_export)
        self.start_btn.setText("Start Export" if is_export else "Start Restore")

    def _load_settings(self):
        self._loading_settings = True
        try:
            exts = self.config.get_extensions()
            self.ext_edit.setText(",".join(exts))
            self.include_md_check.setChecked(self.config.get_include_md())
            self.create_init_check.setChecked(self.config.get_create_init_files())

            self.chunk_spin.blockSignals(True)
            self.chunk_spin.setValue(self.config.get_chunk_size_units())
            self.chunk_spin.blockSignals(False)
        finally:
            self._loading_settings = False

    def _load_recent(self):
        self.recent_combo.blockSignals(True)
        self.recent_combo.clear()
        for p in self.config.get_last_projects():
            self.recent_combo.addItem(p)
        self.recent_combo.blockSignals(False)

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
        path = QFileDialog.getExistingDirectory(self, "Select Directory")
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
        is_export = self.op_combo.currentText() == "Export"
        if is_export:
            path, _ = QFileDialog.getSaveFileName(self, "Save Output", "", "Markdown (*.md)")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select Markdown", "", "Markdown (*.md)")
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
        # Всегда подставляем suggested (раньше — только если поле пустое)
        self.output_edit.setText(suggested_path)

    def save_extensions(self):
        exts = [e.strip() for e in self.ext_edit.text().split(",") if e.strip()]
        if exts:
            self.config.set_extensions(exts)
            QMessageBox.information(self, "Info", "Extensions saved")
        else:
            QMessageBox.warning(self, "Warning", "No extensions specified")

    def save_include_md(self, state):
        if self._loading_settings:
            return
        self.config.set_include_md(state == 2)

    def save_chunk_size(self, val):
        if self._loading_settings:
            return
        self.config.set_chunk_size_units(val)

    def save_create_init(self, state):
        if self._loading_settings:
            return
        self.config.set_create_init_files(state == 2)

    def on_recent_selected(self, idx):
        if idx >= 0:
            self.project_edit.setText(self.recent_combo.currentText())

    def log(self, msg):
        self.log_edit.append(msg)

    def start_generation(self):
        project = self.project_edit.text().strip()
        output = self.output_edit.text().strip()
        operation = self.op_combo.currentText().lower()

        if not project or not Path(project).exists():
            QMessageBox.critical(self, "Error", "Invalid folder path")
            return
        if not output:
            QMessageBox.critical(self, "Error", "Invalid markdown file path")
            return
        if operation == 'restore' and not Path(output).exists():
            QMessageBox.critical(self, "Error", "Invalid markdown file path")
            return

        mode = self.mode_combo.currentText()
        if operation == 'export' and mode == "imports" and not self.entry_edit.text().strip():
            QMessageBox.critical(self, "Error", "Entry point required for imports mode")
            return

        # Не запускаем вторую операцию, пока идёт первая.
        if self._running or self.worker is not None:
            return

        self.config.set_include_md(self.include_md_check.isChecked())
        self.config.set_chunk_size_units(self.chunk_spin.value())
        self.config.set_create_init_files(self.create_init_check.isChecked())
        self.config.save()

        # Освобождаем предыдущего воркера, если прошлый запуск не завершился.
        self._cleanup_worker()
        self._running = True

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

        skip_size = self.config.get_max_file_size() * 1024
        chunk_size = self.chunk_spin.value() * 4096

        self.worker_thread.started.connect(lambda: self.worker.run(
            Path(project),
            self.entry_edit.text().strip(),
            Path(output),
            mode,
            skip_size,
            chunk_size,
            self.include_md_check.isChecked(),
            operation,
            self.create_init_check.isChecked()
        ))

        self.worker_thread.start()

    def cancel_generation(self):
        if self.worker:
            self.worker.cancel()
        self.cancel_btn.setEnabled(False)

    def _cleanup_worker(self):
        """Завершает и освобождает текущего воркера и поток без долгой блокировки UI."""
        if self.worker_thread is not None:
            self.worker_thread.quit()
            # Не блокируем GUI дольше ~2 с; terminate не используем
            if not self.worker_thread.wait(2000):
                # Поток ещё жив — отложим удаление до finished
                thread = self.worker_thread
                worker = self.worker
                thread.finished.connect(thread.deleteLater)
                if worker is not None:
                    thread.finished.connect(worker.deleteLater)
            else:
                self.worker_thread.deleteLater()
                if self.worker is not None:
                    self.worker.deleteLater()
            self.worker_thread = None
            self.worker = None
        elif self.worker is not None:
            self.worker.deleteLater()
            self.worker = None

    def _finish_worker(self):
        """Общий финиш операции: разблокировать UI и освободить воркера."""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self._cleanup_worker()
        self._running = False

    @Slot(int, str)
    def on_progress(self, percent, msg):
        self.progress_bar.setValue(percent)
        self.log(msg)

    @Slot()
    def on_finished(self):
        self.log("Operation finished successfully")
        self._finish_worker()

    @Slot()
    def on_cancelled(self):
        self.log("Operation cancelled")
        self._finish_worker()

    @Slot(str)
    def on_error(self, msg):
        QMessageBox.critical(self, "Error", msg)
        self.log(f"Error: {msg}")
        self._finish_worker()
