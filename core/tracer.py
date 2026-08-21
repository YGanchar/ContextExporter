import ast
from pathlib import Path

ALWAYS_EXCLUDE = {
    '.git', '__pycache__', 'build', 'dist', '.venv', 'venv',
    'node_modules', '.idea', '.vscode', '.pytest_cache', '.mypy_cache',
    '.env', '.archivist.env', '.env.local', '.DS_Store', 'archivist.log'
}

class ImportTracer:
    def __init__(self, root_path: Path, entry_point: str):
        self.root_path = root_path.resolve()
        self.entry_point = entry_point
        self.visited = set()
        self.stack = []
        entry_path = (self.root_path / entry_point).resolve()
        if entry_path.exists():
            self.stack.append(entry_path)

    def _inside_root(self, p: Path) -> bool:
        try:
            p_res = Path(p).resolve()
            p_res.relative_to(self.root_path)
            return True
        except Exception:
            return False

    def _check_path(self, mod_path: Path) -> Path | None:
        candidate = mod_path.with_suffix('.py')
        if candidate.exists():
            cand_res = candidate.resolve()
            if self._inside_root(cand_res):
                return cand_res
        init_path = mod_path / '__init__.py'
        if init_path.exists():
            init_res = init_path.resolve()
            if self._inside_root(init_res):
                return init_res
        return None

    def trace(self) -> list[Path]:
        order = []
        while self.stack:
            current_file = self.stack.pop()
            if current_file in self.visited or not current_file.exists() or current_file.suffix != '.py':
                continue
            if any(part in ALWAYS_EXCLUDE for part in current_file.parts):
                continue
            self.visited.add(current_file)
            order.append(current_file)
            try:
                with open(current_file, 'r', encoding='utf-8') as f:
                    tree = ast.parse(f.read(), filename=str(current_file))
            except Exception:
                continue
            new_files = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        mod_name = alias.name
                        if mod_name.startswith('.'):
                            continue
                        mod_path = self.root_path.joinpath(*mod_name.split('.'))
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
                elif isinstance(node, ast.ImportFrom):
                    mod_name = node.module or ''
                    if not mod_name:
                        continue
                    if node.level > 0:
                        base_dir = current_file.parent
                        for _ in range(node.level - 1):
                            base_dir = base_dir.parent
                        mod_path = base_dir.joinpath(*mod_name.split('.') if mod_name else [])
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
                    else:
                        mod_path = self.root_path.joinpath(*mod_name.split('.'))
                        res = self._check_path(mod_path)
                        if res:
                            new_files.append(res)
            for res in reversed(new_files):
                if res not in self.visited:
                    self.stack.append(res)
        return order
