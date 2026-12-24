from pathlib import Path
import sys

push = ['@SP', 'AM=M+1', 'A=A-1', 'M=D']
pop = ['@SP', 'AM=M-1', 'D=M']
base = {'local':'LCL', 'argument':'ARG', 'this':'THIS', 'that':'THAT'}
binary = {'add':'D+M', 'sub':'M-D', 'and':'D&M', 'or':'D|M'}
unary = {'neg':'-M', 'not':'!M'}

def memory(op, seg, n, name):
    if n < 0 or n > 32767:
        raise ValueError(n)
    if seg == 'constant' and op == 'push':
        if n in (0,1):
            return ['@SP','AM=M+1','A=A-1',f'M={n}']
        return [f'@{n}', 'D=A'] + push
    if seg in base:
        address = [f'@{n}', 'D=A', '@'+base[seg]]
        if op == 'push':
            return address + ['A=D+M','D=M'] + push
        return address + ['D=D+M','@R13','M=D'] + pop + ['@R13','A=M','M=D']
    if seg == 'static':
        dest = f'@{name}.{n}'
    elif seg == 'pointer' and n < 2:
        dest = ['@THIS','@THAT'][n]
    elif seg == 'temp' and n < 8:
        dest = f'@R{5+n}'
    else:
        raise ValueError(seg)
    return [dest,'D=M']+push if op == 'push' else pop+[dest,'M=D']

def compare(op, i):
    stem = f'VM$CMP{i}'
    yes, no, same, done = [stem+s for s in ('T','F','S','E')]
    code = pop + ['@R13','M=D','@SP','A=M-1','D=M']
    if op != 'eq':
        neg, pos = (yes, no) if op == 'lt' else (no, yes)
        code += ['@'+stem,'D;JLT','@R13','D=M','@'+pos,'D;JLT','@'+same,'0;JMP',
                 '('+stem+')','@R13','D=M','@'+neg,'D;JGE','('+same+')','@SP','A=M-1','D=M']
    return code+['@R13','D=D-M','@'+yes,'D;J'+op.upper(),'('+no+')','D=0',
                 '@'+done,'0;JMP','('+yes+')','D=-1','('+done+')','@SP','A=M-1','M=D']

def translate(op, args, name, i):
    if op in ('push','pop'):
        return memory(op, args[0], int(args[1]), name)
    if op in binary:
        return pop + ['A=A-1','M='+binary[op]]
    if op in unary:
        return ['@SP','A=M-1','M='+unary[op]]
    if op in ('eq','gt','lt'):
        return compare(op, i)
    raise ValueError(op)

def commands(p):
    for line in p.read_text().splitlines():
        words = line.split('//')[0].split()
        if words:
            yield words[0], words[1:]

def build(path):
    p = Path(path)
    files = sorted(p.glob('*.vm')) if p.is_dir() else [p]
    if not files:
        raise ValueError(p)
    out = p/(p.name+'.asm') if p.is_dir() else p.with_suffix('.asm')
    lines = []
    for source in files:
        for op, args in commands(source):
            lines += translate(op, args, source.stem, len(lines))
    lines += ['(VM$END)','@VM$END','0;JMP']
    out.write_text('\n'.join(lines)+'\n')

if __name__ == '__main__':
    for path in sys.argv[1:]:
        build(path)
