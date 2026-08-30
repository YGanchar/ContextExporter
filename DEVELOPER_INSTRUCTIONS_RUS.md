# Context Exporter — Инструкция разработчика

## Обзор
Context Exporter — PySide6 GUI + CLI утилита для экспорта структуры Python-проекта в Markdown и обратного восстановления. Поддерживает два режима сбора файлов: по графу импортов и по расширениям. Экспорт разбивает большой вывод на части, сохраняет дерево файлов и поддерживает отмену операций через QThread.

## Структура проекта
```
ContextExporter/
├─ main.py                     # Точка входа GUI
├─ config.ini                  # Пользовательские настройки
├─ requirements.txt
├─ ContextExporter.spec        # PyInstaller spec
├─ cli/
│  └─ cli.py                   # Консольный интерфейс
├─ ui/
│  └─ main_window.py           # Главное окно PySide6, UI логика, worker orchestration
├─ core/
│  ├─ tracer.py                # ImportTracer — обход импортов через AST
│  ├─ scanner.py               # scan_all_files — поиск по расширениям
│  ├─ exporter.py              # write_output, split_and_write — запись и разбиение
│  ├─ io_utils.py              # _read_file_content, build_tree_from_files
│  ├─ restorer.py              # parse_markdown, restore_single_file
│  └─ __init__.py
├─ config/
│  └─ config_manager.py        # Чтение/запись config.ini, дефолты
├─ worker/
│  └─ generator_worker.py      # QObject worker для Export/Restore в отдельном потоке
└─ tests/
   └─ test_tracer.py
```

## Архитектура

### UI слой
`ui/main_window.py` — `ContextExporterApp(QMainWindow)`
- Содержит все виджеты, управление режимами Export/Restore
- Сохраняет настройки в `ConfigManager`
- Запускает `GeneratorWorker` в `QThread`, подключает сигналы progress/finished/error/cancelled
- Drag&Drop для папки, история последних проектов

### Worker
`worker/generator_worker.py` — `GeneratorWorker(QObject)`
- Не блокирует UI, работает в отдельном потоке
- `_run_export` — собирает файлы через `ImportTracer` или `scan_all_files`, читает содержимое через `io_utils._read_file_content`, формирует части и пишет через `exporter.split_and_write`
- `_run_restore` — читает Markdown, парсит через `restorer.parse_markdown`, восстанавливает файлы через `restore_single_file`

### Core

**tracer.py**
- `ImportTracer(root_path, entry_point)` строит стек обхода импортов
- Использует `ast` для парсинга Python файлов
- Поддерживает относительные импорты с уровнем `level > 0`
- `ALWAYS_EXCLUDE` — список папок для исключения: `.git`, `__pycache__`, `build`, `.venv`, `node_modules`, `.idea`, `.vscode` и др.

**scanner.py**
- `scan_all_files(root, extensions)` — рекурсивный обход `rglob`, фильтрует по `ALWAYS_EXCLUDE` и расширениям

**io_utils.py**
- `_read_file_content(path, max_size)` — читает файл с пробой кодировок utf-8, utf-8-sig, latin-1, пропускает файлы больше лимита
- `build_tree_from_files` — формирует список относительных путей с размерами

**exporter.py**
- `split_and_write` — умное разбиение на части по границам модулей, сохраняет преамбулу с заголовком и деревом в каждой части
- Если модуль больше `max_size`, пишется предупреждение и модуль выводится целиком
- Часть 1 перезаписывает исходный путь, последующие — `*_partN.md`

**restorer.py**
- `parse_markdown` — парсит блоки `# relative/path` + ``` ... ```
- Пропускает заголовок `Context Export`
- `restore_single_file` — создает директории, проверяет что путь не выходит за пределы целевой папки, при `create_init=True` создает пустые `__init__.py` вверх по дереву для `.py` файлов

### Конфиг
`config/config_manager.py` — `ConfigManager`
- Хранит настройки в `config.ini` в корне проекта
- Ключи: `extensions`, `include_md`, `max_file_size_kb`, `create_init_files`, `last_projects`
- Методы get/set для каждого параметра, сохранение в файл

## Зависимости
`requirements.txt`:
- PySide6 6.11.2 + Addons + Essentials
- shiboken6
- pyinstaller, pyinstaller-hooks-contrib, altgraph, packaging
- setuptools

Виртуальное окружение `.venv` уже в репозитории.

## Запуск разработки
```bash
source .venv/bin/activate
python main.py
```
Для CLI:
```bash to=bash>
python -m ContextExporter.cli.cli --project /path --output out.md --mode all
```

## Тесты
`tests/test_tracer.py` — простой тест цепочки импортов `a.py -> b.py`. Запуск вручную:
```bash
python tests/test_tracer.py
```

## Сборка
Готовые бинари собираются скриптом `build.sh` (корень репозитории, `.venv` уже на месте):
```bash
./build.sh            # GUI -> dist/ContextExporter  и  CLI -> dist/ContextExporter-cli
./build.sh gui        # только GUI
./build.sh cli        # только CLI
./build.sh clean      # удалить build/ и dist/
```
Под капотом запускает `pyinstaller <spec> --clean`. Спеки: `ContextExporter.spec` (GUI, `--noconsole`) и `ContextExporter-cli.spec` (CLI, `console=True`).

## Конвенции и заметки
- Все пути нормализуются через `Path.resolve()`
- Исключения `ALWAYS_EXCLUDE` применяются и в tracer и в scanner
- При экспорте в режиме `imports` требуется `entry_point`, иначе ошибка
- `max_file_size` передается в байтах в worker, в UI хранится в КБ
- При восстановлении путь файла проверяется через `Path.relative_to` для защиты от `..`
- `create_init_files` используется только при restore и создает `__init__.py` только если файла нет
- UI на русском для чекбоксов, остальное — английские идентификаторы

## Расширение
- Добавить новые расширения — через `ConfigManager.set_extensions`
- Добавить новые фильтры — править `ALWAYS_EXCLUDE`
- Поддержка других языков — расширить `ImportTracer` или добавить отдельные tracer'ы
- Улучшить парсинг Markdown — `restorer.parse_markdown` сейчас простой, можно добавить более строгую валидацию

## Известные проблемы
- `ImportTracer` не обрабатывает `importlib.import_module` динамические импорты
- Относительные импорты с уровнем >1 реализованы упрощенно
- `split_and_write` считает размер по байтам в UTF-8, может быть неточно при разных кодировках
- `--ext` в CLI заменяет расширения из конфига (принимает запятую: `--ext .py,.md`), а не добавляет их

## Безопасность
- Не коммить `config.ini` с путями к реальным проектам
- Не запускать restore в системные папки
- При работе с PyInstaller использовать `qt_hook.py` для корректного копирования Qt плагинов

## Авторы / Участники
Проект создан в ко-креативном процессе человека и искусственного интеллекта.
Подробный список см. в файле `AUTHORS.md`.

## Лицензия
Распространяется под MIT License. См. файл `LICENSE`. Copyright notice сохранён.
