from pathlib import Path
import re
import sys

comp = {
    '0': 42, '1': 63, '-1': 58, 'D': 12, 'A': 48, '!D': 13, '!A': 49,
    '-D': 15, '-A': 51, 'D+1': 31, 'A+1': 55, 'D-1': 14, 'A-1': 50,
    'D+A': 2, 'D-A': 19, 'A-D': 7, 'D&A': 0, 'D|A': 21
}
comp.update({s.replace('A', 'M'): n+64 for s, n in comp.items() if 'A' in s})
jump = ['', 'JGT', 'JEQ', 'JGE', 'JLT', 'JNE', 'JLE', 'JMP']

def assemble(source):
    table = {f'R{i}': i for i in range(16)}
    table.update(SP=0, LCL=1, ARG=2, THIS=3, THAT=4, SCREEN=16384, KBD=24576)
    lines, result = [], []
    symbol = re.compile(r'[a-zA-Z_.$:][a-zA-Z_.$:0-9]*')
    for row in source.splitlines():
        s = ''.join(row.partition('//')[0].split())
        if not s:
            continue
        if s.startswith('('):
            key = s[1:-1]
            if not s.endswith(')') or not symbol.fullmatch(key) or key in table:
                raise ValueError(s)
            table[key] = len(lines)
        else:
            lines.append(s)
    if len(lines) > 32768:
        raise ValueError('ROM full')
    var = 16
    for s in lines:
        if s.startswith('@'):
            key = s[1:]
            if key.isdecimal():
                value = int(key)
            else:
                if not symbol.fullmatch(key):
                    raise ValueError(s)
                if key not in table:
                    table[key] = var
                    var += 1
                value = table[key]
            if value > 32767:
                raise ValueError(s)
        else:
            expr, _, j = s.partition(';')
            dst, _, op = expr.rpartition('=')
            if len(set(dst)) != len(dst) or set(dst) - set('ADM') or op not in comp or j not in jump:
                raise ValueError(s)
            d = sum(1 << i for i, c in enumerate('MDA') if c in dst)
            value = 0xe000 | (comp[op] << 6) | (d << 3) | jump.index(j)
        result.append(f'{value:016b}')
    return '\n'.join(result) + '\n'

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        p = Path(arg)
        for f in sorted(p.rglob('*.asm')) if p.is_dir() else [p]:
            f.with_suffix('.hack').write_text(assemble(f.read_text()), encoding='ascii')
