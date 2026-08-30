import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.exporter import split_and_write


def _strip_preamble(text: str, header: str, tree: str) -> str:
    """Убирает преамбулу (header+tree) с начала текста части, возвращает чистое содержимое."""
    preamble = f"{header}\n{tree}\n\n"
    assert text.startswith(preamble), "часть должна начинаться с преамбулы"
    return text[len(preamble):]


def test_single_small_part():
    # Один блок меньше лимита — создаётся одна часть, preamble один раз.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'ctx.md'
        header = "# Context Export"
        tree = "file.py — 3 bytes"
        parts = ["# file.py\n````\nhi\n````\n"]
        n = split_and_write(out, header, tree, parts, max_size=1024)
        assert n == 1
        assert out.exists()
        assert not (out.parent / 'ctx_part2.md').exists()
        text = out.read_text(encoding='utf-8')
        assert text.count('# Context Export') == 1
        assert _strip_preamble(text, header, tree) == parts[0]


def test_split_on_module_boundary():
    # Два блока суммарно больше лимита — разбиение на 2 части, preamble в каждой.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'ctx.md'
        header = "# Context Export"
        tree = "tree"
        block = "# big.py\n````\n" + ("x" * 500) + "\n````\n"
        parts = [block, block]
        n = split_and_write(out, header, tree, parts, max_size=600)
        assert n == 2
        part2 = Path(tmp) / 'ctx_part2.md'
        assert part2.exists()
        # preamble (шапка+дерево) дублируется в каждой части
        assert part2.read_text(encoding='utf-8').startswith(f"{header}\n{tree}\n\n")


def test_oversized_block_written_entirely():
    # Блок больше лимита — выводится целиком с предупреждением, не рвётся.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'ctx.md'
        header = "# Context Export"
        tree = "tree"
        block = "# huge.py\n````\n" + ("y" * 5000) + "\n````\n"
        parts = [block]
        n = split_and_write(out, header, tree, parts, max_size=600)
        assert n == 1
        text = out.read_text(encoding='utf-8')
        assert '> [WARNING]' in text
        # содержимое блока целое
        assert "y" * 5000 in text


def test_content_integrity_across_parts():
    # Суммарное содержимое всех частей (без preamble) восстанавливает исходные блоки.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'ctx.md'
        header = "# Context Export"
        tree = "file_a.py — 10 bytes\nfile_b.py — 10 bytes"
        b_a = "# file_a.py\n````\n" + ("a" * 400) + "\n````\n"
        b_b = "# file_b.py\n````\n" + ("b" * 400) + "\n````\n"
        parts = [b_a, b_b]
        n = split_and_write(out, header, tree, parts, max_size=600)
        assert n == 2
        collected = ""
        for f in sorted(Path(tmp).glob('ctx*.md')):
            collected += _strip_preamble(f.read_text(encoding='utf-8'), header, tree)
        assert collected == b_a + b_b


def test_creates_target_directory():
    # Создаёт несуществующую родительскую папку для вывода.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'nested' / 'deep' / 'ctx.md'
        n = split_and_write(out, "# h", "t", ["# f\n````\nc\n````\n"], max_size=1024)
        assert n == 1
        assert out.exists()


if __name__ == '__main__':
    tests = [
        test_single_small_part,
        test_split_on_module_boundary,
        test_oversized_block_written_entirely,
        test_content_integrity_across_parts,
        test_creates_target_directory,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
