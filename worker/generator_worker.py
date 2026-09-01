from PySide6.QtCore import QObject, Signal, Slot
import threading
from pathlib import Path
from core.tracer import ImportTracer
from core.scanner import scan_all_files
from core.io_utils import build_tree_from_files, _read_file_content
from core.exporter import split_and_write
from core.restorer import parse_markdown, restore_single_file, collect_part_files

class GeneratorWorker(QObject):
    progress = Signal(int, str)
    finished = Signal()
    cancelled = Signal()
    error = Signal(str)

    def __init__(self):
        super().__init__()
        # Plain threading.Event: GUI ставит его синхронно из своего потока,
        # поэтому флаг виден воркеру сразу, а не через отложенный (queued) слот.
        self._cancel_event = threading.Event()

    def cancel(self):
        # Обычный метод, а не Slot: вызывается из GUI-потока напрямую, поэтому
        # не ставится в очередь event loop'а рабочего потока и срабатывает мгновенно.
        self._cancel_event.set()

    @Slot()
    def run(self, project_path: Path, entry_point: str, output_path: Path, mode: str, max_size: int, chunk_size: int, include_md: bool, operation: str = 'export', create_init: bool = False):
        # Если отмена пришла ещё до старта — не начинаем работу.
        if self._cancel_event.is_set():
            self.cancelled.emit()
            return
        try:
            self._cancel_event.clear()
            if operation == 'restore':
                self._run_restore(output_path, project_path, create_init)
            else:
                self._run_export(project_path, entry_point, output_path, mode, max_size, chunk_size, include_md)
        except Exception as e:
            self.error.emit(str(e))

    def _run_export(self, project_path: Path, entry_point: str, output_path: Path, mode: str, max_size: int, chunk_size: int, include_md: bool):
        root = Path(project_path).resolve()
        if not root.exists():
            self.error.emit("Project path does not exist")
            return
        
        if mode == 'imports':
            tracer = ImportTracer(root, entry_point)
            if not tracer.entry_found:
                self.error.emit(f"Entry point not found: {entry_point}")
                return
            files = tracer.trace()
            if include_md:
                md_files = scan_all_files(root, ['.md'])
                existing = set(files)
                for md_file in md_files:
                    if md_file not in existing:
                        files.append(md_file)
                files = sorted(files)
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
            if self._cancel_event.is_set():
                self.cancelled.emit()
                return
            percent = int(i / total * 100) if total > 0 else 100
            self.progress.emit(percent, f"Processing {f.name}")
            content = _read_file_content(f, max_size)
            rel = f.relative_to(root)
            # length-prefixed: заголовок / длина в символах / контент. Разделителем
            # служит длина, а не строка-фенс, поэтому даже .md-файлы с четырьмя
            # бэтиками внутри контента восстанавливаются без потерь.
            parts.append(f"# {rel}\n{len(content)}\n{content}\n")
        
        header = f"# Context Export\nProject: {root}\nMode: {mode}\nFiles: {len(files)}"
        tree = build_tree_from_files(files, root)
        parts_count = split_and_write(output_path, header, tree, parts, chunk_size)
        
        if parts_count > 1:
            self.progress.emit(100, f"Content was split into {parts_count} parts.")
        self.finished.emit()
        
    def _run_restore(self, md_path: Path, target_dir: Path, create_init: bool):
        if not md_path.exists():
            self.error.emit("Markdown file does not exist")
            return

        target_dir = Path(target_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)

        # Находим все части экспорта (base.md, base_part2.md, ...)
        part_files = collect_part_files(md_path)
        if len(part_files) > 1:
            self.progress.emit(0, f"Found {len(part_files)} parts, reading all...")
        else:
            self.progress.emit(0, "Reading markdown file...")

        # Читаем и парсим все части, объединяем
        parsed_files = []
        for pf in part_files:
            with open(pf, 'r', encoding='utf-8') as f:
                parsed_files.extend(parse_markdown(f.read()))

        total = len(parsed_files)
        self.progress.emit(20, f"Found {total} files to restore.")
        restored_count = 0

        for i, (rel_path, file_content) in enumerate(parsed_files, 1):
            if self._cancel_event.is_set():
                self.cancelled.emit()
                return

            percent = 20 + int(i / total * 80) if total > 0 else 100
            self.progress.emit(percent, f"Restoring {rel_path}")

            if restore_single_file(target_dir, rel_path, file_content, create_init):
                restored_count += 1

        self.progress.emit(100, f"Restore complete! {restored_count} files written.")
        self.finished.emit()