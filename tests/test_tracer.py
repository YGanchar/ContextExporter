import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.tracer import ImportTracer

def test_simple_chain():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'a.py').write_text('import b\n')
        (root / 'b.py').write_text('# b\n')
        tracer = ImportTracer(root, 'a.py')
        order = tracer.trace()
        assert len(order) >= 1
        assert order[0].name == 'a.py'

def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def test_from_pkg_import_mod_namespace():
    # 'from pkg import mod', pkg без __init__.py (namespace-пакет)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, 'main.py', 'from pkg import mod\n')
        _write(root, 'pkg/mod.py', 'X = 1\n')
        files = ImportTracer(root, 'main.py').trace()
        names = {f.name for f in files}
        assert 'main.py' in names
        assert 'mod.py' in names, f"подмодуль namespace не найден: {names}"


def test_from_pkg_import_mod_with_init():
    # pkg с __init__.py: должны найтись и пакет, и подмодуль
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, 'main.py', 'from pkg import mod\n')
        _write(root, 'pkg/__init__.py', '')
        _write(root, 'pkg/mod.py', 'X = 1\n')
        files = ImportTracer(root, 'main.py').trace()
        names = {f.name for f in files}
        assert 'mod.py' in names
        assert '__init__.py' in names


def test_relative_from_dot_pkg_import_mod():
    # 'from .pkg import mod'
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, 'main.py', 'from .pkg import mod\n')
        _write(root, 'pkg/mod.py', 'X = 1\n')
        files = ImportTracer(root, 'main.py').trace()
        names = {f.name for f in files}
        assert 'mod.py' in names


def test_no_stdlib_leak():
    # 'from os import path' не должен тянуть stdlib
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, 'main.py', 'from os import path\n')
        files = ImportTracer(root, 'main.py').trace()
        names = {f.name for f in files}
        assert names == {'main.py'}


def test_no_regression_absolute_and_dotted():
    # 'import a.b.c' и 'from a import b' (b — подмодуль) продолжают работать
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _write(root, 'main.py', 'import a.b.c\nfrom a import b\n')
        _write(root, 'a/b.py', 'Y = 1\n')
        _write(root, 'a/b/c.py', 'Z = 1\n')
        files = ImportTracer(root, 'main.py').trace()
        names = {f.name for f in files}
        assert 'c.py' in names
        assert 'b.py' in names


if __name__ == '__main__':
    tests = [
        test_simple_chain,
        test_from_pkg_import_mod_namespace,
        test_from_pkg_import_mod_with_init,
        test_relative_from_dot_pkg_import_mod,
        test_no_stdlib_leak,
        test_no_regression_absolute_and_dotted,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
