import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.restorer import parse_markdown, restore_single_file


def _md_file(rel: str, content: str) -> str:
    return f"# {rel}\n````\n{content}\n````\n"


def test_parse_markdown_multiple_files():
    md = _md_file('main.py', 'X = 1\n') + _md_file('pkg/mod.py', 'Y = 2\n')
    parsed = parse_markdown(md)
    paths = {p for p, _ in parsed}
    assert paths == {'main.py', 'pkg/mod.py'}
    by_path = dict(parsed)
    assert by_path['main.py'] == 'X = 1\n'
    assert by_path['pkg/mod.py'] == 'Y = 2\n'


def test_parse_markdown_skips_export_header():
    # Заголовок "# Context Export" не должен трактоваться как имя файла.
    md = "# Context Export\nProject: /tmp\n# main.py\n````\nX = 1\n````\n"
    parsed = parse_markdown(md)
    paths = {p for p, _ in parsed}
    assert paths == {'main.py'}


def test_parse_markdown_with_warnings():
    # Пустые строки и > [WARNING] между заголовком и fence пропускаются.
    # Контент между fence без завершающего переноса -> join даёт 'X = 1'.
    md = "# main.py\n> [WARNING]: file too large\n\n\n````\nX = 1\n````\n"
    parsed = parse_markdown(md)
    assert parsed == [('main.py', 'X = 1')]


def test_restore_roundtrip():
    # Сборка из блоков -> разбор -> восстановление -> совпадение содержимого.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'proj'
        root.mkdir()
        (root / 'main.py').write_text('X = 1\n', encoding='utf-8')
        (root / 'pkg').mkdir()
        (root / 'pkg' / 'mod.py').write_text('Y = 2\n', encoding='utf-8')

        parts = [
            _md_file('main.py', (root / 'main.py').read_text(encoding='utf-8')),
            _md_file('pkg/mod.py', (root / 'pkg' / 'mod.py').read_text(encoding='utf-8')),
        ]
        # Дерево из build_tree_from_files — строки «file.py — N bytes», без «# ».
        # (Строка «# ...» парсером parse_markdown считывается как заголовок файла.)
        header = "# Context Export"
        tree = "main.py — 5 bytes\npkg/mod.py — 9 bytes"
        md = header + "\n" + tree + "\n\n" + "".join(parts)
        parsed = parse_markdown(md)

        target = Path(tmp) / 'restored'
        for rel, content in parsed:
            assert restore_single_file(target, rel, content)
        assert (target / 'main.py').read_text(encoding='utf-8') == 'X = 1\n'
        assert (target / 'pkg' / 'mod.py').read_text(encoding='utf-8') == 'Y = 2\n'


def test_restore_rejects_path_traversal():
    # Путь вне целевой папки должен отклоняться, а не писать за пределы.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'safe'
        target.mkdir()
        leaked = Path(tmp) / 'escaped.txt'
        ok = restore_single_file(target, '../../../escaped.txt', 'poison\n')
        assert ok is False
        assert not leaked.exists()


def test_restore_create_init():
    # create_init=True создаёт __init__.py в родительских директориях .py-файла.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'proj'
        ok = restore_single_file(target, 'pkg/sub/mod.py', 'Z = 1\n', create_init=True)
        assert ok
        assert (target / 'pkg' / '__init__.py').exists()
        assert (target / 'pkg' / 'sub' / '__init__.py').exists()
        # для .md-файлов __init__.py не создаётся
        target2 = Path(tmp) / 'proj2'
        restore_single_file(target2, 'readme.md', 'hi\n', create_init=True)
        assert not (target2 / '__init__.py').exists()


if __name__ == '__main__':
    tests = [
        test_parse_markdown_multiple_files,
        test_parse_markdown_skips_export_header,
        test_parse_markdown_with_warnings,
        test_restore_roundtrip,
        test_restore_rejects_path_traversal,
        test_restore_create_init,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
