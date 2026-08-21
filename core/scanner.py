from pathlib import Path
from .tracer import ALWAYS_EXCLUDE

def scan_all_files(root_path: Path, extensions=None):
    if extensions is None:
        extensions = ['.py', '.json', '.md', '.txt', '.yaml', '.yml', '.sh', '.ini']
    found_files = []
    for path in root_path.rglob('*'):
        if not path.is_file():
            continue
        if any(part in ALWAYS_EXCLUDE for part in path.parts):
            continue
        if path.suffix.lower() in extensions:
            found_files.append(path.resolve())
    return sorted(found_files)
