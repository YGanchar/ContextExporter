from pathlib import Path
from .tracer import ALWAYS_EXCLUDE
from config.config_manager import DEFAULTS

def scan_all_files(root_path: Path, extensions=None):
    # Расширения по умолчанию — единый источник: config_manager.DEFAULTS.
    # GUI, CLI и config.ini тоже читают их оттуда, поэтому расхождений больше нет.
    if extensions is None:
        extensions = DEFAULTS['extensions']
    found_files = []
    for path in root_path.rglob('*'):
        if not path.is_file():
            continue
        if any(part in ALWAYS_EXCLUDE for part in path.parts):
            continue
        if path.suffix.lower() in extensions:
            found_files.append(path.resolve())
    return sorted(found_files)
