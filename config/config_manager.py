import configparser
import sys
from pathlib import Path
from typing import List

# Безопасное определение пути к config.ini при сборке в PyInstaller (.exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent.parent

CONFIG_PATH = BASE_DIR / 'config.ini'

DEFAULTS = {
    'extensions': ['.py', '.json', '.txt', '.yaml', '.yml', '.sh', '.ini'],
    'include_md': False,
    'max_file_size_kb': 1024,  # "Пропускаемый" лимит одного файла — только в config.ini
    'create_init_files': False,
    'chunk_size_units': 8,  # Лимит одной части экспорта, в единицах х4096 байт
}

class ConfigManager:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if CONFIG_PATH.exists():
            self.config.read(CONFIG_PATH)
        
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
