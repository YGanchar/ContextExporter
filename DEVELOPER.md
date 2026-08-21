# Context Exporter — Описание для разработчика

## Обзор
Context Exporter — инструмент для сбора контекста проекта в единый Markdown-файл. Поддерживает два режима:
- **imports** — обход по цепочке импортов от файла точки входа с сохранением порядка вызовов
- **all** — плоское сканирование всех файлов заданных типов

## Архитектура

```
core/
  tracer.py      — ImportTracer с DFS обходом, проверка путей внутри проекта
  scanner.py     — scan_all_files с ALWAYS_EXCLUDE
  io_utils.py    — безопасное чтение файлов с лимитом размера, fallback кодировок
  exporter.py    — запись вывода, разбивка на части
config/
  config_manager.py — чтение/запись config.ini, последние проекты, расширения, флаг md
worker/
  generator_worker.py — GeneratorWorker(QObject) с сигналами progress/finished/cancelled/error, поддержка отмены
ui/
  main_window.py — PySide6 UI, drag & drop, recent projects, валидация, suggest output
cli/
  cli.py — консольный интерфейс
main.py — точка входа GUI
```

## Ключевые классы

### ImportTracer
- `__init__(root_path, entry_point)` — инициализирует стек с файлом точки входа
- `_inside_root(p)` — проверяет, что путь внутри root через `relative_to`
- `_check_path(mod_path)` — ищет файл `.py` или пакет `__init__.py` внутри проекта
- `trace()` — DFS обход, возвращает список `Path` в порядке вызовов, entry первым

### ConfigManager
Хранит настройки в `config.ini` рядом с приложением:
- `extensions` — список расширений для режима all
- `include_md` — флаг включения md
- `last_projects` — последние 5 проектов

### GeneratorWorker
- `run(project_path, entry_point, output_path, mode, max_size, include_md)`
- Эмитит `progress(percent, msg)`, `finished`, `cancelled`, `error`
- Поддержка отмены через флаг `_cancelled`

## Анализ main.py

`main.py` — минимальная точка входа GUI:
```python
import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import ContextExporterApp

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ContextExporterApp()
    window.show()
    sys.exit(app.exec())
```

Файл не содержит логики экспорта, только создает QApplication, инициализирует главное окно и запускает цикл событий. Вся работа выполняется в `ui/main_window.py`, `worker/generator_worker.py` и модулях `core/`. Для запуска требуется PySide6 и корректно настроенный `QT_PLUGIN_PATH`.

## Сборка

Требуется PySide6 и pyinstaller в виртуальном окружении:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install PySide6 pyinstaller
pyinstaller ContextExpotrer.spec
```

В репозитории файл спецификации называется `ContextExpotrer.spec` с опечаткой в имени. В текущей версии `runtime_hooks` в spec пуст, хотя в проекте присутствует `qt_hook.py`, который задает переменную `QT_PLUGIN_PATH`. Для корректной сборки hook нужно подключить в `runtime_hooks` spec.

Готовый бинарник создается в `dist/ContextExpotrer`.

## Требования к коду
- Все пути проверяются на нахождение внутри `root_path`
- Чтение файлов с лимитом размера и fallback кодировок
- UI не блокируется, генерация в отдельном QThread
- Настройки сохраняются при изменении, не на каждый ввод

## Тесты
Базовый тест `tests/test_tracer.py` проверяет простой обход цепочки импортов.

## Расширение
- Добавить `ALWAYS_EXCLUDE` в конфиг
- Добавить предпросмотр дерева без генерации
- Добавить CLI с теми же параметрами
</atem: to 