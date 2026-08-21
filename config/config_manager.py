import configparser
from pathlib import Path
from typing import List

CONFIG_PATH = Path(__file__).parent.parent / 'config.ini'

DEFAULTS = {
    'extensions': ['.py', '.json', '.txt', '.yaml', '.yml', '.sh', '.ini'],
    'include_md': False,
    'max_file_size_kb': 1024,
    'create_init_files': False, # Новая настройка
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

    # Новые методы для __init__.py
    def get_create_init_files(self) -> bool:
        try:
            return self.config.getboolean('App', 'create_init_files', fallback=DEFAULTS['create_init_files'])
        except Exception:
            return DEFAULTS['create_init_files']

    def set_create_init_files(self, val: bool):
        self.config['App']['create_init_files'] = str(int(bool(val)))
        self.save()