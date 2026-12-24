from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '10'))
from hw10 import Jack, sources

def compile_file(path):
    vm = Jack(path.read_text()).compile()
    path.with_suffix('.vm').write_text(vm, encoding='utf-8')

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        for path in sources(arg):
            compile_file(path)
