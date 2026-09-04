import sys
from pathlib import Path
import tempfile
import importlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config.config_manager as config_manager


def _fresh_manager(tmp: Path):
    # Перенаправляем CONFIG_PATH в temp, чтобы тест не трогал реальный config.ini.
    cfg_path = tmp / 'config.ini'
    config_manager.CONFIG_PATH = cfg_path
    return config_manager.ConfigManager()


def test_defaults_when_file_missing():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        assert cfg.get_include_md() is False
        assert cfg.get_max_file_size() == 1024
        assert cfg.get_chunk_size_units() == 8
        assert cfg.get_create_init_files() is False
        assert '.py' in cfg.get_extensions()


def test_roundtrip_scalar_and_bool():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        cfg.set_max_file_size(2048)
        cfg.set_chunk_size_units(16)
        cfg.set_include_md(True)
        cfg.set_create_init_files(True)
        assert cfg.get_max_file_size() == 2048
        assert cfg.get_chunk_size_units() == 16
        assert cfg.get_include_md() is True
        assert cfg.get_create_init_files() is True


def test_extensions_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        cfg.set_extensions(['.py', '.json', '.md'])
        assert cfg.get_extensions() == ['.py', '.json', '.md']


def test_last_projects_lifo_capped():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        cfg.add_last_project('/a')
        cfg.add_last_project('/b')
        cfg.add_last_project('/a')  # перемещается в начало
        projects = cfg.get_last_projects()
        assert projects[0] == '/a'
        assert '/b' in projects
        assert len(projects) <= 5
        # дубликат не дублируется
        assert projects.count('/a') == 1


def test_archive_getters_defaults_and_roundtrip():
    # Дефолты: набор расширений общий для инструмента, а extra_files пуст —
    # списки конкретных проектов задаёт пользователь в своём config.ini.
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        arch = cfg.get_archive_extensions()
        assert '.py' in arch and '.md' in arch
        assert cfg.get_extra_files() == []

        cfg.set_archive_extensions(['.py', '.toml'])
        cfg.set_extra_files(['.gitignore', 'Makefile'])
        assert cfg.get_archive_extensions() == ['.py', '.toml']
        assert cfg.get_extra_files() == ['.gitignore', 'Makefile']


def test_persist_across_reopen():
    # Значения сохраняются в файл и читаются заново.
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _fresh_manager(Path(tmp))
        cfg.set_chunk_size_units(32)
        cfg.set_extensions(['.py'])
        reopened = config_manager.ConfigManager()
        assert reopened.get_chunk_size_units() == 32
        assert reopened.get_extensions() == ['.py']


if __name__ == '__main__':
    tests = [
        test_defaults_when_file_missing,
        test_roundtrip_scalar_and_bool,
        test_extensions_roundtrip,
        test_archive_getters_defaults_and_roundtrip,
        test_last_projects_lifo_capped,
        test_persist_across_reopen,
    ]
    for t in tests:
        t()
    print(f'{len(tests)} tests passed')
