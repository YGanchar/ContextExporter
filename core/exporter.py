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
    Умное деление на части по границам модулей.
    Возвращает количество созданных частей.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base = output_path.stem
    ext = output_path.suffix
    dir_path = output_path.parent
    
    # Заголовок и дерево файлов будут записаны в начале каждой части
    preamble = f"{header}\n{tree}\n\n"
    preamble_size = len(preamble.encode('utf-8'))
    
    part_num = 1
    
    def get_part_path(num: int) -> Path:
        if num == 1:
            return output_path
        return dir_path / f"{base}_part{num}{ext}"
            
    current_path = get_part_path(part_num)
    current_file = open(current_path, 'w', encoding='utf-8')
    current_file.write(preamble)
    current_size = preamble_size
    
    try:
        for block in parts:
            block_size = len(block.encode('utf-8'))
            
            # Случай 1: Модуль сам по себе больше лимита (даже без заголовка)
            if block_size > max_size:
                # Если в текущем файле уже есть модули, закрываем его и открываем новый
                if current_size > preamble_size:
                    current_file.close()
                    part_num += 1
                    current_path = get_part_path(part_num)
                    current_file = open(current_path, 'w', encoding='utf-8')
                    current_file.write(preamble)
                    current_size = preamble_size
                    
                # Пишем предупреждение и сам модуль целиком
                warning = f"> [WARNING]: The following module exceeds the max size limit ({block_size} > {max_size} bytes) and is output entirely.\n\n"
                current_file.write(warning)
                current_file.write(block)
                current_size += len(warning.encode('utf-8')) + block_size
                
            # Случай 2: Модуль влезает, но не остается места в текущем файле
            elif current_size + block_size > max_size:
                # Закрываем текущий файл и начинаем новый
                current_file.close()
                part_num += 1
                current_path = get_part_path(part_num)
                current_file = open(current_path, 'w', encoding='utf-8')
                current_file.write(preamble)
                current_size = preamble_size
                
                # Пишем модуль в новый файл
                current_file.write(block)
                current_size += block_size
                
            # Случай 3: Модуль нормально влезает в текущий файл
            else:
                current_file.write(block)
                current_size += block_size
                
    finally:
        if not current_file.closed:
            current_file.close()
            
    return part_num