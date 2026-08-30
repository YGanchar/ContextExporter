import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# GUI/воркер-тесты требуют PySide6 — гонятся через .venv. Если его нет, пропускаются.
try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEventLoop, QTimer, Qt, QThread
    _QT_AVAILABLE = True
except Exception:
    _QT_AVAILABLE = False


def _wait_signal(signal, timeout_ms=8000):
    """Ждёт сигнал или таймаут. Возвращает True, только если сигнал реально пришёл."""
    state = {"got": False}

    def on_signal(*_):
        state["got"] = True
        loop.quit()

    loop = QEventLoop()
    # QueuedConnection: on_signal выполнится в главном потоке, а не в воркере.
    signal.connect(on_signal, Qt.QueuedConnection)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(timeout_ms)
    loop.exec()
    timer.stop()
    # Источник сигнала может уже удалиться (deleteLater в cleanup воркера),
    # поэтому отписка обернута в защиту от RuntimeError.
    try:
        signal.disconnect(on_signal)
    except RuntimeError:
        pass
    return state["got"]


def _wait_flag(ref, timeout_ms=8000):
    """Ждёт, пока ref['got'] не станет True, или таймаут."""
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(timeout_ms)
    loop.exec()


def _make_app():
    from ui.main_window import ContextExporterApp
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return ContextExporterApp()


def _setup_export(app, project: Path, output: Path):
    app.op_combo.setCurrentText("Export")
    app.project_edit.setText(str(project))
    app.entry_edit.setText("main.py")
    app.mode_combo.setCurrentText("all")
    app.output_edit.setText(str(output))


def test_gui_export_happy_path():
    # Реальный start_generation -> finished; проверяем файл и состояние UI (cleanup).
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        proj = tmp / "proj"
        proj.mkdir()
        (proj / "main.py").write_text("from pkg import mod\nimport os\n", encoding="utf-8")
        (proj / "pkg").mkdir()
        (proj / "pkg" / "mod.py").write_text("X = 1\n", encoding="utf-8")
        out = tmp / "ctx.md"

        app = _make_app()
        _setup_export(app, proj, out)

        app.start_generation()
        # Ждём finished потока (QThread.finished), а не worker.finished:
        # слот GUI on_finished вызывает worker_thread.wait(), блокируя event loop,
        # поэтому ожидание по worker.finished зависело бы в очереди после него.
        assert _wait_signal(app.worker_thread.finished), "finished потока не пришёл вовремя"
        assert out.exists(), "output-файл не создан"
        text = out.read_text(encoding="utf-8")
        assert "# pkg/mod.py" in text
        assert "# main.py" in text
        # _finish_worker/_cleanup_worker: UI разблокирован, воркер освобождён
        assert app._running is False
        assert app.worker is None
        assert app.worker_thread is None
        assert app.start_btn.isEnabled()


def test_gui_double_start_guard():
    # Пока _running=True, повторный старт игнорируется (воркер не создаётся).
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        proj = tmp / "proj"
        proj.mkdir()
        (proj / "main.py").write_text("X = 1\n", encoding="utf-8")
        out = tmp / "ctx.md"

        app = _make_app()
        _setup_export(app, proj, out)
        app._running = True
        app.start_generation()
        assert app.worker is None, "guard двойного запуска не сработал"
        assert app.worker_thread is None


def test_worker_cancel_mid_operation():
    # Отмена в середине цикла (между файлами) прерывает экспорт: fired cancelled,
    # finished не должен, оставшиеся файлы не обрабатываются.
    import time
    from worker.generator_worker import GeneratorWorker
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        proj = tmp / "proj"
        proj.mkdir()
        # ~100 МБ: обработка >200 мс, поэтому отмена в 50 мс попадает в цикл.
        # chunk_size большой -> split_and_write делает 1 кусок и не доминирует:
        # именно читающий цикл (с проверкой отмены) определяет длительность.
        for i in range(500):
            (proj / f"mod{i}.py").write_text("x\n" * 50000, encoding="utf-8")  # ~100 КБ
        out = tmp / "ctx.md"

        worker = GeneratorWorker()
        thread = QThread()
        worker.moveToThread(thread)
        cancelled = {"got": False}
        finished = {"got": False}
        loop = QEventLoop()

        # Отправляем сигнал отмены на соединении до старта, чтобы не было гонки.
        def fire_cancelled():
            cancelled["got"] = True
            loop.quit()

        worker.cancelled.connect(fire_cancelled)
        worker.finished.connect(lambda: finished.update(got=True))
        thread.started.connect(lambda: worker.run(
            proj, "mod0.py", out, "all", 100_000_000, 100_000_000, False, "export"))

        thread.start()
        # Отменяем напрямую, а не через QTimer: в GIL-окружении event loop
        # главного потока голодает пока воркер грузит CPU/IO, и таймер срабатывает
        # слишком поздно. time.sleep отдаёт GIL воркеру, затем ставим флаг синхронно.
        time.sleep(0.05)
        worker.cancel()

        QTimer.singleShot(8000, loop.quit)  # страховка от зависания
        loop.exec()
        thread.quit()
        thread.wait(5000)

        assert cancelled["got"], "отмена не прервала операцию"
        assert not finished["got"], "finished should not fire after cancel"


if __name__ == "__main__":
    if not _QT_AVAILABLE:
        print("skipped: PySide6 not available (run via .venv)")
        sys.exit(0)
    tests = [
        test_gui_export_happy_path,
        test_gui_double_start_guard,
        test_worker_cancel_mid_operation,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {t.__name__}: {e}")
    print(f"{passed}/{len(tests)} passed")
