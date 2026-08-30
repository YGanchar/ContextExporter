import os
from pathlib import Path
from .tracer import ALWAYS_EXCLUDE
from config.config_manager import DEFAULTS

def scan_all_files(root_path: Path, extensions=None):
    # Расширения по умолчанию — единый источник: config_manager.DEFAULTS.
    if extensions is None:
        extensions = DEFAULTS['extensions']

    # Нормализуем: и '.py', и 'py' → '.py'
    ext_set = set()
    for e in extensions:
        e = e.strip().lower()
        if not e:
            continue
        if not e.startswith('.'):
            e = '.' + e
        ext_set.add(e)

    found_files = []
    root_str = str(root_path.resolve())

    # os.walk + prune исключённых каталогов — быстрее rglob на больших деревьях
    for dirpath, dirnames, filenames in os.walk(root_str, topdown=True):
        dirnames[:] = [d for d in dirnames if d not in ALWAYS_EXCLUDE]

        for name in filenames:
            if name in ALWAYS_EXCLUDE:
                continue
            path = Path(dirpath) / name
            if path.suffix.lower() not in ext_set:
                continue
            found_files.append(path.resolve())

    return sorted(found_files)
