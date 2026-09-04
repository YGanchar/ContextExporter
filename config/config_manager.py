import configparser
import os
import sys
from pathlib import Path
from typing import List

# Путь к config.ini:
#  - dev-режим (python main.py): рядом с проектом, как раньше.
#  - собранный бинарник (PyInstaller): в user-конфиг, т.к. каталог установки
#    на Windows часто read-only, а на Linux/Mac конфиг в user-доме — стандарт.
def _frozen_config_dir() -> Path:
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA')
        if not base:
            # Редкий случай (урезанная сессия без APPDATA) — fallback в профиль.
            base = str(Path.home() / 'AppData' / 'Roaming')
        return Path(base) / 'ContextExporter'
    # Linux / macOS: уважаем XDG_CONFIG_HOME, иначе дефолт XDG (~/.config).
    xdg = os.environ.get('XDG_CONFIG_HOME')
    if not xdg:
        xdg = str(Path.home() / '.config')
    return Path(xdg) / 'ContextExporter'

if getattr(sys, 'frozen', False):
    BASE_DIR = _frozen_config_dir()
else:
    BASE_DIR = Path(__file__).parent.parent

CONFIG_PATH = BASE_DIR / 'config.ini'

# Старый путь (до выноса конфига в user-дом) — для миграции.
_LEGACY_FROZEN_PATH = Path(sys.executable).parent / 'config.ini' if getattr(sys, 'frozen', False) else None


def _migrate_legacy_config() -> None:
    """Если новый конфиг пуст, а старый (рядом с бинарником) существует — копируем.

    Вызывается один раз при первом импорте модуля в frozen-режиме.
    """
    if _LEGACY_FROZEN_PATH is None:
        return
    try:
        if CONFIG_PATH.exists() and _LEGACY_FROZEN_PATH.exists():
            # Новый уже есть — старый оставляем как есть (пользователь может удалить).
            return
        if _LEGACY_FROZEN_PATH.exists() and not CONFIG_PATH.exists():
            BASE_DIR.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copy2(_LEGACY_FROZEN_PATH, CONFIG_PATH)
    except OSError as e:
        # Миграция — nice-to-have; не роняем приложение, если что-то пошло не так.
        print(f"[config] legacy config migration failed: {e}", file=sys.stderr)


_migrate_legacy_config()

DEFAULTS = {
    'extensions': ['.py', '.json', '.txt', '.yaml', '.yml', '.sh', '.ini'],
    # Полный фиксированный набор расширений для архивации проекта целиком
    # (с документацией, серверными сервисами и спецификациями). Используется
    # флагом --archive, чтобы следующие экспорты не требовали ручного подбора.
    'archive_extensions': [
        '.py', '.json', '.txt', '.yaml', '.yml', '.sh', '.ini',
        '.md', '.service', '.spec',
    ],
    # Файлы без расширения — сканер по расширениям их не ловит, но они часть
    # проекта, поэтому --archive добавляет их в архив. Список индивидуален
    # для каждого проекта, поэтому дефолт пустой: нужные файлы перечисляются
    # в config.ini пользователя (например: extra_files = .gitignore,llmctl).
    'extra_files': [],
    'include_md': False,
    'max_file_size_kb': 1024,  # "Пропускаемый" лимит одного файла — только в config.ini
    'create_init_files': False,
    'chunk_size_units': 8,  # Лимит одной части экспорта, в единицах х4096 байт
}

class ConfigManager:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if CONFIG_PATH.exists():
            try:
                self.config.read(CONFIG_PATH, encoding='utf-8')
            except Exception as e:
                # Повреждённый/не-UTF-8 конфиг: используем дефолты, но сообщаем,
                # чтобы пользователь понял, почему настройки «сбросились».
                print(f"[config] failed to read {CONFIG_PATH}: {e}; using defaults",
                      file=sys.stderr)

        # Если секции App нет или config.ini не существовал, создаём с дефолтами
        needs_save = False
        if 'App' not in self.config:
            self.config['App'] = {}
            needs_save = True

        # Проверяем, все ли ключи есть, если нет — добавляем дефолты
        for key, default_val in DEFAULTS.items():
            if key not in self.config['App']:
                if isinstance(default_val, bool):
                    self.config['App'][key] = str(int(default_val))
                elif isinstance(default_val, list):
                    self.config['App'][key] = ','.join(default_val)
                else:
                    self.config['App'][key] = str(default_val)
                needs_save = True

        # Если добавляли дефолты, сохраняем config.ini
        if needs_save:
            self.save()

    def save(self):
        # mkdir здесь, а не на уровне модуля: тесты, перенаправляющие
        # CONFIG_PATH в tmp, не создают каталог в user-доме при импорте.
        try:
            CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
                self.config.write(f)
        except OSError as e:
            # Не роняем приложение, если каталог недоступен для записи,
            # но сообщаем — иначе «Extensions saved» будет ложной.
            print(f"[config] failed to save {CONFIG_PATH}: {e}", file=sys.stderr)

    def get_extensions(self) -> List[str]:
        ext = self.config.get('App', 'extensions', fallback=','.join(DEFAULTS['extensions']))
        return [e.strip() for e in ext.split(',') if e.strip()]

    def set_extensions(self, exts: List[str]):
        self.config['App']['extensions'] = ','.join(exts)
        self.save()

    def get_archive_extensions(self) -> List[str]:
        ext = self.config.get('App', 'archive_extensions',
                              fallback=','.join(DEFAULTS['archive_extensions']))
        return [e.strip() for e in ext.split(',') if e.strip()]

    def set_archive_extensions(self, exts: List[str]):
        self.config['App']['archive_extensions'] = ','.join(exts)
        self.save()

    def get_extra_files(self) -> List[str]:
        raw = self.config.get('App', 'extra_files',
                              fallback=','.join(DEFAULTS['extra_files']))
        return [e.strip() for e in raw.split(',') if e.strip()]

    def set_extra_files(self, files: List[str]):
        self.config['App']['extra_files'] = ','.join(files)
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

    def get_chunk_size_units(self) -> int:
        try:
            return self.config.getint('App', 'chunk_size_units', fallback=DEFAULTS['chunk_size_units'])
        except Exception:
            return DEFAULTS['chunk_size_units']

    def set_chunk_size_units(self, val: int):
        self.config['App']['chunk_size_units'] = str(int(val))
        self.save()

    def get_create_init_files(self) -> bool:
        try:
            return self.config.getboolean('App', 'create_init_files', fallback=DEFAULTS['create_init_files'])
        except Exception:
            return DEFAULTS['create_init_files']

    def set_create_init_files(self, val: bool):
        self.config['App']['create_init_files'] = str(int(bool(val)))
        self.save()
