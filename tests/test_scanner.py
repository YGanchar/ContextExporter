import sys
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.scanner import scan_all_files


def _make_project(tmp: Path):
    (tmp / 'src').mkdir(parents=True)
    (tmp / 'src' / 'main.py').write_text('print("hi")\n', encoding='utf-8')
    (tmp / 'app.ini').write_text('[x]\n', encoding='utf-8')
    # Скрытые каталоги окружений/кэшей — не должны попадать в выгрузку.
    for hidden in ('.venv', '.verify-venv', '.tox', '.ruff_cache'):
        d = tmp / hidden / 'lib'
        d.mkdir(parents=True)
        (d / 'junk.py').write_text('JUNK = 1\n', encoding='utf-8')


def test_hidden_env_dirs_excluded():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _make_project(root)
        files = scan_all_files(root, ['.py', '.ini'])
        rels = sorted(str(f.relative_to(root)) for f in files)
        assert rels == ['app.ini', 'src/main.py'], f"лишние файлы: {rels}"


def test_verify_venv_not_scanned_even_as_explicit_ext():
    # Регрессия аудита 2026-09-04: .verify-venv затягивала сотни файлов
    # site-packages в режим all.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _make_project(root)
        files = scan_all_files(root, ['.py', '.json', '.txt', '.yaml', '.ini'])
        assert not any('.verify-venv' in f.parts for f in files)
        assert not any('.venv' in f.parts for f in files)


if __name__ == '__main__':
    tests = [
        test_hidden_env_dirs_excluded,
        test_verify_venv_not_scanned_even_as_explicit_ext,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
