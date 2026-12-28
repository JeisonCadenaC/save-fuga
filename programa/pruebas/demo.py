# La ventana con la PS5 simulada. demo.py <temporal> <copias> <puerto> [es|en]; cambia el estado escribiendo en <temporal>/orden.txt
import sys, time
from simulada import montar, motor
import app
m, ps5, tmp = montar(sys.argv[1], sys.argv[2])
if len(sys.argv) > 4: m.c['idioma'] = sys.argv[4]; motor.textos.usar(sys.argv[4])
motor.bajar = lambda url: (time.sleep(1), b'\x7fELF de mentira')[1]; motor.PIEZAS['modulo']['sha256'] = __import__('hashlib').sha256(b'\x7fELF de mentira').hexdigest()
class S(app.http.server.ThreadingHTTPServer): pass
_i = S.__init__; app.http.server.ThreadingHTTPServer = lambda d, h: S((d[0], int(sys.argv[3])), h)
app.dialogo = lambda *a, **k: ''
s = app.servidor(m, 'prueba'); print('listo', flush=True)
while True:
    time.sleep(0.3)
    try: t = (tmp/'orden.txt').read_text()
    except OSError: continue
    (tmp/'orden.txt').unlink(); exec(t); m._ultimo_elf = m._ultimo_ftp = m._ultimo_intento = 0
