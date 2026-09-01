from pathlib import Path
from typing import List, Tuple

# Разделитель код-блока в старом (небезопасном) формате. Сохраняется только для
# обратной совместимости при чтении уже сделанных выгрузок; новые выгрузки
# используют length-prefixed формат (см. _parse_new), где разделителем служит
# строка с длиной в символах, а не сам текст блока.
FENCE = '````'


def collect_part_files(md_path: Path) -> List[Path]:
    """Возвращает [md_path, md_path_part2, md_path_part3, ...] в порядке номеров.

    Экспорт при превышении chunk_size создаёт base.md, base_part2.md, base_part3.md, ...
    Эта функция по первому файлу находит все части, чтобы restore читал их все.
    """
    base = md_path.stem
    ext = md_path.suffix
    dir_path = md_path.parent
    parts = [md_path]
    num = 2
    while (dir_path / f"{base}_part{num}{ext}").exists():
        parts.append(dir_path / f"{base}_part{num}{ext}")
        num += 1
    return parts


def parse_markdown(md_content: str) -> List[Tuple[str, str]]:
    """Разбирает выгрузку на (rel_path, content) и возвращает список файлов.

    Формат определяется структурно, а не по наличию бэтиков в тексте:
      * length-prefixed (новый) — после заголовка файла идёт строка с длиной в
        символах, затем ровно столько символов контента. Вложенные бэтики и
        любые символы в контенте не могут сломать парсинг.
      * four-backtick (устаревший) — после заголовка стоит строка из четырёх
        бэтиков; сохраняется для чтения старых выгрузок.
    """
    if _is_legacy_format(md_content):
        return _parse_legacy(md_content)
    return _parse_new(md_content)


def _skip_preamble(text: str, n: int) -> int:
    """Возвращает позицию начала первого заголовка файла (`# {rel}`).

    Пропускает шапку (`# Context Export`, Project/Mode/Files) и дерево файлов.
    Работает для обоих форматов, так как заголовок файла в них одинаковый.
    """
    pos = 0
    while pos < n:
        line_end = text.find('\n', pos)
        line = text[pos:line_end] if line_end != -1 else text[pos:]
        stripped = line.strip()
        if stripped.startswith('# ') and 'Context Export' not in stripped:
            return pos
        if line_end == -1:
            break
        pos = line_end + 1
    return n


def _is_legacy_format(md_content: str) -> bool:
    """Признак старого формата: после заголовка файла стоит строка ` ```` ``.

    Проверка структурная (заголовок файла + fence), поэтому выгрузка с бэтиками
    внутри контента не определяется как legacy — длина строки после заголовка
    в новом формате всегда числовая. Между заголовком и fence могут быть пустые
    строки и `> [WARNING]` (как в _parse_legacy), поэтому они пропускаются.
    """
    n = len(md_content)
    pos = _skip_preamble(md_content, n)
    if pos >= n:
        return False
    # Переходим за первую строку — сам заголовок файла.
    line_end = md_content.find('\n', pos)
    if line_end == -1:
        return False
    pos = line_end + 1
    # Пропускаем пустые строки и строки предупреждений до строки fence.
    while pos < n:
        line_end = md_content.find('\n', pos)
        line = md_content[pos:line_end] if line_end != -1 else md_content[pos:]
        if line_end == -1:
            return False
        stripped = line.strip()
        if stripped == '' or stripped.startswith('> [WARNING]'):
            pos = line_end + 1
            continue
        break
    return stripped == FENCE


def _parse_legacy(md_content: str) -> List[Tuple[str, str]]:
    """Парсинг старого формата с четырёхбэтиковыми разделителями.

    Работает, только если контент файлов не содержит строк из четырех бэтиков.
    Используется исключительно для чтения уже старых выгрузок.
    """
    files = []
    lines = md_content.split('\n')
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        if line.startswith('# ') and 'Context Export' not in line:
            file_path = line[2:].strip()
            i += 1
            while i < n and (lines[i].strip() == '' or lines[i].strip().startswith('> [WARNING]')):
                i += 1
            if i < n and lines[i].strip() == FENCE:
                i += 1
                content_lines = []
                while i < n and lines[i].strip() != FENCE:
                    content_lines.append(lines[i])
                    i += 1
                # Закрывающий FENCE опционален в конце файла (обрезанный/битый экспорт)
                if i < n and lines[i].strip() == FENCE:
                    i += 1
                files.append((file_path, '\n'.join(content_lines)))
                continue
        i += 1
    return files


def _parse_new(md_content: str) -> List[Tuple[str, str]]:
    """Парсинг нового length-prefixed формата.

    Каждый файл занимает блок:
        # {rel}
        {длина_контента_в_символах}
        {контент}
    Контент читается фиксированным количеством символов, поэтому вложенные бэтики
    (в том числе четыре подряд) и любые другие символы в контенте не могут
    сломать парсинг — разделителем служит длина, а не строка.
    """
    files = []
    text = md_content
    n = len(text)
    pos = _skip_preamble(text, n)
    while pos < n:
        # Заголовок файла: `# {rel}`.
        line_end = text.find('\n', pos)
        if line_end == -1:
            break
        line = text[pos:line_end]
        if not (line.startswith('# ') and 'Context Export' not in line):
            break
        rel = line[2:].strip()
        pos = line_end + 1

        # Строка с длиной.
        line_end = text.find('\n', pos)
        if line_end == -1:
            len_line = text[pos:]
            pos = n
        else:
            len_line = text[pos:line_end]
            pos = line_end + 1
        try:
            length = int(len_line.strip())
        except ValueError:
            break
        if length < 0:
            break

        # Ровно `length` символов контента.
        content = text[pos:pos + length]
        pos += length
        # Отделяющий контент перевод строки (мы его добавляем при записи).
        if pos < n and text[pos] == '\n':
            pos += 1
        files.append((rel, content))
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
