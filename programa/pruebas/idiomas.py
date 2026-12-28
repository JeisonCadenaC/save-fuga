# Que no falte ni sobre ninguna traducción, y que cada una conserve sus huecos. Sin argumentos.
import ast, re, sys
from html.parser import HTMLParser
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); P = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(P))
from textos import EN
usadas, sueltas = set(), []
ES = re.compile(r'[áéíóúñ¿¡«]|\b(la|el|los|las|una?|que|con|para|esa?|est[aeá]|ya|no|del?|tu|en)\b', re.I)
for f in ('motor.py', 'app.py'):
    a = ast.parse((P/f).read_text('utf-8')); docs, dentro = set(), set()
    for n in ast.walk(a):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(n): docs.add(id(n.body[0].value))
        if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'T':
            indices = {id(s.slice) for s in ast.walk(n) if isinstance(s, ast.Subscript)}
            for c in ast.walk(n):
                if isinstance(c, ast.Constant) and id(c) not in indices: dentro.add(id(c)); usadas.add(c.value)
    for n in ast.walk(a):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs | dentro and ' ' in n.value and ES.search(n.value): sueltas.append((f, n.lineno, n.value[:70]))
w = (P/'web/index.html').read_text('utf-8'); html, js = w.split('<script>')
class H(HTMLParser):
    ver = False
    def handle_starttag(self, t, at):
        self.ver = self.ver or t == 'body'
        for k, v in at:
            if self.ver and k in ('aria-label', 'title', 'placeholder'): usadas.add(v) if v in EN else ES.search(v) and sueltas.append(('html', self.getpos()[0], v))
    def handle_data(self, d):
        d = d.strip()
        if self.ver and d: usadas.add(d) if d in EN else ES.search(d) and sueltas.append(('html', self.getpos()[0], d[:70]))
H().feed(html)
for t in re.findall(r"T\((.*)", js): usadas |= {x for x in re.findall(r"'([^'\n]*)'", t) if x in EN or ES.search(x) and ' ' in x and '<' not in x and '#' not in x}
limpio = re.sub(r'/\*.*?\*/|(?m:^\s*//.*$)', '', js, flags=re.S)
for x in re.findall(r"'([^'\n]*)'|`([^`\n]*)`", limpio):
    x = x[0] or x[1]
    if ' ' in x and x not in usadas and re.search(r'[áéíóúñ¿¡«]', x): sueltas.append(('js', 0, x[:70]))
import motor
piezas = {z[k] for z in motor.PIEZAS.values() for k in ('nombre', 'para')}; usadas |= piezas      # se traducen al enseñarlas
sueltas = [s for s in sueltas if s[2] != 'Español' and not any(p.startswith(s[2]) for p in piezas)]
faltan, sobran = sorted(u for u in usadas if isinstance(u, str) and u not in EN and ES.search(u)), sorted(k for k in EN if k not in usadas)
hueco = lambda s: sorted(re.findall(r'%[sd]|\{\d\}', s))
mal = [k for k, v in EN.items() if hueco(k) != hueco(v) or not v.strip()]
print('usadas', len(usadas & set(EN)), 'de', len(EN)); print('sin traducir:', faltan); print('sobran:', sobran); print('sin pasar por T:', sueltas); print('huecos distintos:', mal)
sys.exit(1 if faltan or sobran or sueltas or mal else print('IDIOMAS BIEN'))
