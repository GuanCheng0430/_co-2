from html import escape
from pathlib import Path
import re
import sys

keywords = set('class constructor function method field static var int char boolean void true false null this let do if else while return'.split())
symbols = '{}()[].,;+-*/&|<>=~'
pattern = re.compile(r'//[^\n]*|/\*.*?\*/|\s+|"[^"\n]*"|[A-Za-z_]\w*|\d+|.', re.S)

def tokens(source):
    for token in pattern.findall(source):
        if token.isspace() or token.startswith(('//','/*')):
            continue
        if token.startswith('"'):
            yield 'stringConstant', token[1:-1]
        elif token in keywords:
            yield 'keyword', token
        elif token in symbols:
            yield 'symbol', token
        elif token.isdecimal() and int(token) < 32768:
            yield 'integerConstant', token
        elif token.isidentifier():
            yield 'identifier', token
        else:
            raise SyntaxError(token)

def tag(kind, value):
    return f'<{kind}> {escape(value, quote=False)} </{kind}>'

class Jack:
    binary = {'+':'add','-':'sub','*':'call Math.multiply 2','/':'call Math.divide 2',
              '&':'and','|':'or','<':'lt','>':'gt','=':'eq'}
    def __init__(self, source):
        self.words = list(tokens(source))
        self.pos = self.depth = self.counter = 0
        self.xml, self.vm = [], []
        self.fields, self.locals = {}, {}
        self.count = dict(static=0, this=0)

    def peek(self):
        return self.words[self.pos][1] if self.pos < len(self.words) else None

    def line(self, text):
        self.xml.append('  ' * self.depth + text)

    def open(self, name):
        self.line('<'+name+'>')
        self.depth += 1

    def close(self, name):
        self.depth -= 1
        self.line('</'+name+'>')

    def take(self, expected=None):
        kind, value = self.words[self.pos]
        if expected is not None and value != expected:
            raise SyntaxError(f'expected {expected}, found {value}')
        self.pos += 1
        self.line(tag(kind,value))
        return value

    def emit(self, *lines):
        self.vm.extend(lines)

    def define(self, kind, typ, name):
        scope = self.fields if kind in ('static','this') else self.locals
        if name in scope:
            raise SyntaxError(name)
        scope[name] = (typ, f'{kind} {self.count[kind]}')
        self.count[kind] += 1

    def lookup(self, name):
        return self.locals.get(name, self.fields.get(name))

    def declarations(self, local):
        label = 'varDec' if local else 'classVarDec'
        self.open(label)
        storage = {'var':'local','field':'this','static':'static'}[self.take()]
        typ = self.take()
        while True:
            self.define(storage,typ,self.take())
            if self.peek() != ',':
                break
            self.take(',')
        self.take(';')
        self.close(label)

    def compile(self):
        self.open('class')
        self.take('class')
        self.name = self.take()
        self.take('{')
        while self.peek() in ('static','field'):
            self.declarations(False)
        while self.peek() in ('function','method','constructor'):
            self.subroutine()
        self.take('}')
        self.close('class')
        if self.pos != len(self.words):
            raise SyntaxError(self.peek())
        return '\n'.join(self.vm)+'\n'

    def subroutine(self):
        self.open('subroutineDec')
        mode = self.take()
        self.take()
        name = self.take()
        self.locals = {}
        self.count.update(local=0, argument=0)
        if mode == 'method':
            self.define('argument',self.name,'this')
        self.take('(')
        self.open('parameterList')
        while self.peek() != ')':
            self.define('argument', self.take(), self.take())
            if self.peek() != ',':
                break
            self.take(',')
        self.close('parameterList')
        self.take(')')
        self.open('subroutineBody')
        self.take('{')
        while self.peek() == 'var':
            self.declarations(True)
        self.emit(f'function {self.name}.{name} {self.count["local"]}')
        if mode == 'constructor':
            self.emit('push constant '+str(self.count['this']),'call Memory.alloc 1','pop pointer 0')
        elif mode == 'method':
            self.emit('push argument 0','pop pointer 0')
        self.statements()
        self.take('}')
        self.close('subroutineBody')
        self.close('subroutineDec')

    def block(self):
        self.take('{')
        self.statements()
        self.take('}')

    def statements(self):
        self.open('statements')
        while self.peek() in ('let','if','while','do','return'):
            cmd = self.peek()
            self.open(cmd+'Statement')
            self.take()
            if cmd == 'let':
                slot = self.lookup(self.take())[1]
                array = self.peek()=='['
                if array:
                    self.index(slot)
                self.take('=')
                self.expression()
                self.take(';')
                if array:
                    self.emit('pop temp 0','pop pointer 1','push temp 0','pop that 0')
                else:
                    self.emit('pop '+slot)
            elif cmd == 'do':
                self.call(self.take())
                self.take(';')
                self.emit('pop temp 0')
            elif cmd == 'return':
                if self.peek() == ';':
                    self.emit('push constant 0')
                else:
                    self.expression()
                self.take(';')
                self.emit('return')
            else:
                i = str(self.counter)
                self.counter += 1
                if cmd == 'while':
                    self.emit('label LOOP'+i)
                self.take('(')
                self.expression()
                self.take(')')
                self.emit('if-goto BODY'+i,'goto SKIP'+i,'label BODY'+i)
                self.block()
                if cmd == 'while':
                    self.emit('goto LOOP'+i)
                elif self.peek() == 'else':
                    self.emit('goto END'+i,'label SKIP'+i)
                    self.take('else')
                    self.block()
                    self.emit('label END'+i)
                    self.close('ifStatement')
                    continue
                self.emit('label SKIP'+i)
            self.close(cmd+'Statement')
        self.close('statements')

    def expression(self):
        self.open('expression')
        self.term()
        while self.peek() in self.binary:
            op = self.take()
            self.term()
            self.emit(self.binary[op])
        self.close('expression')

    def index(self, slot):
        self.emit('push '+slot)
        self.take('[')
        self.expression()
        self.take(']')
        self.emit('add')

    def term(self):
        self.open('term')
        kind, word = self.words[self.pos]
        self.take()
        if kind == 'integerConstant':
            self.emit('push constant '+word)
        elif kind == 'stringConstant':
            self.emit('push constant '+str(len(word)), 'call String.new 1')
            for c in word:
                self.emit('push constant '+str(ord(c)),'call String.appendChar 2')
        elif word == '(':
            self.expression()
            self.take(')')
        elif word in ('-','~'):
            self.term()
            self.emit('neg' if word=='-' else 'not')
        elif word == 'this':
            self.emit('push pointer 0')
        elif word in ('true','false','null'):
            self.emit('push constant 0')
            if word == 'true':
                self.emit('not')
        elif self.peek() in ('.','('):
            self.call(word)
        elif self.peek() == '[':
            self.index(self.lookup(word)[1])
            self.emit('pop pointer 1','push that 0')
        else:
            self.emit('push '+self.lookup(word)[1])
        self.close('term')

    def call(self,name):
        n = 0
        if self.peek() == '.':
            self.take('.')
            obj = self.lookup(name)
            if obj:
                name = obj[0]
                self.emit('push '+obj[1])
                n = 1
            name += '.' + self.take()
        else:
            self.emit('push pointer 0')
            name = self.name+'.'+name
            n = 1
        self.take('(')
        self.open('expressionList')
        while self.peek() != ')':
            self.expression()
            n += 1
            if self.peek() != ',':
                break
            self.take(',')
        self.close('expressionList')
        self.take(')')
        self.emit(f'call {name} {n}')

def sources(p):
    p = Path(p)
    return sorted(p.glob('*.jack')) if p.is_dir() else [p]

if __name__ == '__main__':
    for path in sys.argv[1:]:
        for p in sources(path):
            j = Jack(p.read_text())
            j.compile()
            stream = ['<tokens>']+[tag(k,v) for k,v in j.words]+['</tokens>']
            p.with_name(p.stem+'T.xml').write_text('\n'.join(stream)+'\n')
            p.with_suffix('.xml').write_text('\n'.join(j.xml)+'\n')
