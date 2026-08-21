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

if __name__ == '__main__':
    test_simple_chain()
    print('test passed')
