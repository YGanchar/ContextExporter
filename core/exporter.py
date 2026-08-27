from pathlib import Path
from typing import List

def write_output(output_path: Path, header: str, tree: str, content: str):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(header + "\n")
        f.write(tree + "\n\n")
        f.write(content)

def split_and_write(output_path: Path, header: str, tree: str, parts: List[str], max_size: int = 5*1024*1024) -> int:
    """
    Smart split into parts on module boundaries.
    Returns number of created parts.
    """
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        raise RuntimeError(f"Could not create target directory: {e}")

    base = output_path.stem
    ext = output_path.suffix
    dir_path = output_path.parent
    
    # Header and file tree will be written at the beginning of each part
    preamble = f"{header}\n{tree}\n\n"
    preamble_size = len(preamble.encode('utf-8'))
    
    part_num = 1
    
    def get_part_path(num: int) -> Path:
        if num == 1:
            return output_path
        return dir_path / f"{base}_part{num}{ext}"
            
    current_path = get_part_path(part_num)
    
    # Обработка ошибок ввода-вывода при записи файлов
    try:
        current_file = open(current_path, 'w', encoding='utf-8')
    except Exception as e:
        raise RuntimeError(f"Failed to open output file {current_path}: {e}")

    current_file.write(preamble)
    current_size = preamble_size
    
    try:
        for block in parts:
            block_size = len(block.encode('utf-8'))
            
            # Case 1: Module itself is larger than limit (even without header)
            if block_size > max_size:
                if current_size > preamble_size:
                    current_file.close()
                    part_num += 1
                    current_path = get_part_path(part_num)
                    current_file = open(current_path, 'w', encoding='utf-8')
                    current_file.write(preamble)
                    current_size = preamble_size
                    
                warning = f"> [WARNING]: The following module exceeds the max size limit ({block_size} > {max_size} bytes) and is output entirely.\n\n"
                current_file.write(warning)
                current_file.write(block)
                current_size += len(warning.encode('utf-8')) + block_size
                
            # Case 2: Module fits, but there is no space left in current file
            elif current_size + block_size > max_size:
                current_file.close()
                part_num += 1
                current_path = get_part_path(part_num)
                current_file = open(current_path, 'w', encoding='utf-8')
                current_file.write(preamble)
                current_size = preamble_size
                
                current_file.write(block)
                current_size += block_size
                
            # Case 3: Module fits normally in current file
            else:
                current_file.write(block)
                current_size += block_size
                
    except PermissionError:
        raise RuntimeError(f"Permission denied while writing to: {current_path}")
    except OSError as e:
        raise RuntimeError(f"I/O error while writing export file: {e}")
    finally:
        if current_file and not current_file.closed:
            current_file.close()
            
    return part_num
