import argparse
from pathlib import Path
from core.tracer import ImportTracer
from core.scanner import scan_all_files
from core.io_utils import build_tree_from_files, build_markdown_from_files
from core.exporter import write_output

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project', required=True)
    parser.add_argument('--entry', default='')
    parser.add_argument('--output', required=True)
    parser.add_argument('--mode', choices=['imports','all'], default='all')
    args = parser.parse_args()
    root = Path(args.project).resolve()
    if args.mode == 'imports':
        tracer = ImportTracer(root, args.entry)
        files = tracer.trace()
    else:
        files = scan_all_files(root)
    header = f"# Context Export\nProject: {root}\nMode: {args.mode}"
    tree = build_tree_from_files(files, root)
    content = build_markdown_from_files(files, root)
    write_output(Path(args.output), header, tree, content)
    print("Done")

if __name__ == '__main__':
    main()
