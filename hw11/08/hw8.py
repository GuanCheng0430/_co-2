from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '07'))
from hw7 import commands, push, pop, translate

def call(name, n, label):
    return [f'@{n}','D=A','@R13','M=D','@'+name,'D=A','@R14','M=D',
            '@'+label,'D=A','@VM$CALL','0;JMP','('+label+')']

def enter():
    code = ['(VM$CALL)'] + push
    for reg in ('LCL','ARG','THIS','THAT'):
        code += ['@'+reg,'D=M'] + push
    code += ['@SP','D=M','@LCL','M=D','@5','D=D-A','@R13','D=D-M',
             '@ARG','M=D','@R14','A=M','0;JMP']
    return code

def restore():
    code = ['@LCL','D=M','@R13','M=D','@5','A=D-A','D=M','@R14','M=D']
    code += pop + ['@ARG','A=M','M=D','@ARG','D=M+1','@SP','M=D']
    for reg in ('THAT','THIS','ARG','LCL'):
        code += ['@R13','AM=M-1','D=M','@'+reg,'M=D']
    return code + ['@R14','A=M','0;JMP']

def build(path, bootstrap=None):
    p = Path(path)
    files = sorted(p.glob('*.vm')) if p.is_dir() else [p]
    if not files:
        raise ValueError(p)
    out = p/(p.name+'.asm') if p.is_dir() else p.with_suffix('.asm')
    code = []
    if bootstrap is True or (bootstrap is None and p.is_dir() and (p/'Sys.vm').exists()):
        code = ['@256','D=A','@SP','M=D'] + call('Sys.init',0,'VM$START')
        code += ['@VM$END','0;JMP']
    for file in files:
        scope = file.stem
        for op, args in commands(file):
            if op == 'function':
                scope = args[0]
                code.append(f'({scope})')
                code += ['@SP','A=M','M=0','@SP','M=M+1'] * int(args[1])
            elif op in ('goto','label','if-goto'):
                label = scope+'$'+args[0]
                if op == 'label':
                    code += ['('+label+')']
                elif op == 'goto':
                    code += ['@'+label,'0;JMP']
                else:
                    code += pop + ['@'+label,'D;JNE']
            elif op == 'call':
                code += call(args[0],int(args[1]),'VM$RET'+str(len(code)))
            elif op == 'return':
                code += ['@VM$RETURN','0;JMP']
            else:
                code += translate(op,args,file.stem,len(code))
    code += ['(VM$END)','@VM$END','0;JMP']
    code += enter() + ['(VM$RETURN)'] + restore()
    out.write_text('\n'.join(code)+'\n')
    return out

if __name__ == '__main__':
    for path in sys.argv[1:]:
        build(path)
