"""Command-line interface for ContextExporter.

Two subcommands mirror the GUI:

  * export    — collect project files into one or more Markdown parts
  * restore   — write files back into a directory from a Markdown export

Configuration defaults (extensions, chunk size, max file size, include_md)
are read from config.ini via ConfigManager; every option can be overridden on
the command line. All heavy lifting lives in core.*, so this module only wires
arguments to those functions.
"""
import argparse
import sys
from pathlib import Path

from core.tracer import ImportTracer
from core.scanner import scan_all_files
from core.io_utils import build_tree_from_files, _read_file_content
from core.exporter import split_and_write
from core.restorer import parse_markdown, restore_single_file, collect_part_files
from config.config_manager import ConfigManager


def _select_files(root: Path, mode: str, entry: str, extensions, include_md: bool) -> list[Path]:
    """Return the list of files to export for the given mode."""
    if mode == 'imports':
        if not entry:
            raise ValueError("mode='imports' requires --entry")
        tracer = ImportTracer(root, entry)
        if not tracer.entry_found:
            raise ValueError(f"Entry point not found: {entry}")
        files = tracer.trace()
        if include_md:
            existing = set(files)
            files.extend(p for p in scan_all_files(root, ['.md']) if p not in existing)
        return sorted(files)

    exts = list(extensions)
    if include_md and '.md' not in exts:
        exts = exts + ['.md']
    return scan_all_files(root, exts)


def _export(root: Path, entry: str, output: Path, mode: str,
            extensions, include_md: bool, max_size: int, chunk_size: int) -> None:
    files = _select_files(root, mode, entry, extensions, include_md)

    parts = []
    for f in files:
        content = _read_file_content(f, max_size)
        rel = f.relative_to(root)
        # length-prefixed: заголовок / длина в символах / контент. Разделителем
        # служит длина, а не строка-фенс, поэтому даже .md-файлы с четырьмя
        # бэтиками внутри контента восстанавливаются без потерь.
        parts.append(f"# {rel}\n{len(content)}\n{content}\n")

    header = f"# Context Export\nProject: {root}\nMode: {mode}\nFiles: {len(files)}"
    tree = build_tree_from_files(files, root)
    parts_count = split_and_write(output, header, tree, parts, chunk_size)

    if parts_count > 1:
        print(f"Exported {len(files)} files into {parts_count} parts -> {output}")
    else:
        print(f"Exported {len(files)} files -> {output}")


def _restore(markdown: Path, target: Path, create_init: bool) -> None:
    if not markdown.exists():
        raise ValueError(f"Markdown file does not exist: {markdown}")
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)

    # Читаем все части экспорта (base.md, base_part2.md, ...)
    part_files = collect_part_files(markdown)
    if len(part_files) > 1:
        print(f"Found {len(part_files)} parts, reading all...")

    parsed = []
    for pf in part_files:
        with open(pf, 'r', encoding='utf-8') as f:
            parsed.extend(parse_markdown(f.read()))

    restored = sum(
        1 for rel_path, file_content in parsed
        if restore_single_file(target, rel_path, file_content, create_init)
    )
    print(f"Restored {restored}/{len(parsed)} files -> {target}")


def _parse_extensions(value: str, fallback: list[str]) -> list[str]:
    if not value:
        return list(fallback)
    return [e.strip() for e in value.split(',') if e.strip()]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='contextexporter',
        description='Export a Python project to Markdown and restore it back.',
    )
    sub = parser.add_subparsers(dest='command', required=True)

    exp = sub.add_parser('export', help='Export project files to Markdown')
    exp.add_argument('-p', '--project', required=True, help='Project root folder')
    exp.add_argument('-o', '--output', required=True, help='Output Markdown path')
    exp.add_argument('--mode', choices=['imports', 'all'], default='all',
                     help="imports: follow the import graph from --entry "
                          "(default): scan files by extensions")
    exp.add_argument('--entry', default='', help='Entry point (relative path) for mode=imports')
    exp.add_argument('--include-md', action='store_true', help='Include .md files in the export')
    exp.add_argument('--ext', default='',
                     help='Comma-separated extension override, e.g. ".py,.json"')
    exp.add_argument('--chunk', type=int, default=None,
                     help='Chunk size in units of 4096 bytes (overrides config.ini)')
    exp.add_argument('--max-size', type=int, default=None,
                     help='Max single-file size in bytes before it is skipped '
                          '(overrides config.ini)')

    res = sub.add_parser('restore', help='Restore files from a Markdown export')
    res.add_argument('-i', '--input', required=True, help='Input Markdown file')
    res.add_argument('-p', '--project', required=True, help='Target folder to restore into')
    res.add_argument('--create-init', action='store_true',
                     help='Recursively create empty __init__.py files')

    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)
    config = ConfigManager()

    try:
        if args.command == 'export':
            root = Path(args.project).resolve()
            if not root.exists():
                raise ValueError(f"Project path does not exist: {args.project}")

            extensions = _parse_extensions(args.ext, config.get_extensions())
            max_size = args.max_size if args.max_size is not None else config.get_max_file_size() * 1024
            chunk_units = args.chunk if args.chunk is not None else config.get_chunk_size_units()
            chunk_size = chunk_units * 4096

            _export(root, args.entry, Path(args.output), args.mode,
                    extensions, args.include_md, max_size, chunk_size)
        elif args.command == 'restore':
            _restore(Path(args.input), Path(args.project), args.create_init)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
