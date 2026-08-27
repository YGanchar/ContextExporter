from pathlib import Path
from typing import List

def _read_file_content(path: Path, max_size: int = 1024*1024) -> str:
    # max_size больше не обрезает содержимое: файл читается целиком, в т.ч. > лимита.
    # Большие модули разбирает split_and_write (Case 1) — они выдаются целиком
    # в отдельную часть с предупреждением, так что на ресторе данные не теряются.
    try:
        encodings = ['utf-8', 'utf-8-sig', 'latin-1']
        for enc in encodings:
            try:
                with open(path, 'r', encoding=enc) as f:
                    return f.read()
            except Exception:
                continue
        return "[Unable to read file]"
    except Exception:
        return "[Unable to read file]"

def build_tree_from_files(files: List[Path], root_path: Path) -> str:
    lines = []
    for f in files:
        rel = f.relative_to(root_path)
        lines.append(f"{rel} — {f.stat().st_size} bytes")
    return "\n".join(lines)
