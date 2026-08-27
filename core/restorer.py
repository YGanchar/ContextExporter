from pathlib import Path
from typing import List, Tuple

FENCE = '````'  # было '```' — расширили разделитель, чтобы контент с тройными бэктиками
                 # (например, README/.md-файлы через include_md) не ломал парсинг

def parse_markdown(md_content: str) -> List[Tuple[str, str]]:
    files = []
    lines = md_content.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('# ') and 'Context Export' not in line:
            file_path = line[2:].strip()
            i += 1
            while i < len(lines) and (lines[i].strip() == '' or lines[i].strip().startswith('> [WARNING]')):
                i += 1
            if i < len(lines) and lines[i].strip() == FENCE:
                i += 1
                content_lines = []
                while i < len(lines) and lines[i].strip() != FENCE:
                    content_lines.append(lines[i])
                    i += 1
                if i < len(lines) and lines[i].strip() == FENCE:
                    files.append((file_path, '\n'.join(content_lines)))
        i += 1
        
    return files

def restore_single_file(target_dir: Path, rel_path_str: str, content: str, create_init: bool = False) -> bool:
    target_dir = target_dir.resolve()
    rel_path = Path(rel_path_str)
    
    full_path = (target_dir / rel_path).resolve()
    try:
        full_path.relative_to(target_dir)
    except ValueError:
        return False
        
    full_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)

    # Если требуется, создаем __init__.py в родительских директориях
    if create_init and full_path.suffix == '.py':
        current_dir = full_path.parent
        while current_dir != target_dir:
            init_file = current_dir / '__init__.py'
            if not init_file.exists():
                init_file.touch()
            current_dir = current_dir.parent
            
    return True
