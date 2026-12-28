# prueba.py <carpeta temporal> <copias de una PS5>
import hashlib, shutil, sys, time
from simulada import P, V, X, montar, motor
from motor import Fallo
m, ps5, tmp = montar(sys.argv[1], sys.argv[2], vigilar=False)
ok = lambda n: print('bien:', n)
def falla(texto, f, *a):
    try: f(*a)
    except Fallo as e: assert texto in str(e), str(e); return
    raise SystemExit('debía fallar: ' + texto)
huella = lambda *s: {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (tmp/'vodka').rglob('*') if f.is_file() and any(x in str(f) for x in s)}
def ver(fase): m._ultimo_elf = 0; m.mirar_ps5(); assert m.ps5['fase'] == fase, m.ps5

# --- instalación nueva: descarga lo que falta y no acepta otra cosa
import urllib.error
buenas, claves = {k: z['url'] for k, z in motor.PIEZAS.items()}, m.claves
elf = b'\x7fELF' + b'x' * 100; motor.PIEZAS['modulo']['sha256'] = hashlib.sha256(elf).hexdigest(); assert m.faltan() == ['modulo']
motor.bajar = lambda url: b'otra cosa'; falla('no es lo que esperaba', m.descargar); assert not m.modulo.exists() and m.faltan() == ['modulo']
def sin_red(url): raise urllib.error.URLError('sin red')
motor.bajar = sin_red; falla('Comprueba tu conexión', m.descargar); m.c['ps5_ip'] = '10.0.0.5'; m.inyectar(); assert m.ps5['fase'] == 'error' and ps5.inyecciones == 0; m.c['ps5_ip'] = ''
motor.bajar = lambda url: {buenas['modulo']: elf}[url]; m.descargar(); assert m.faltan() == [] and m.modulo.read_bytes() == elf
m.modulo.write_bytes(elf + b'!'); assert m.faltan() == ['modulo']; m.descargar(); m.ps5.update(fase='buscando', error=''); ok('descarga lo que falta y rechaza lo que no coincide')

# --- la conexión, sola
ps5.encendida = False; ver('buscando'); ps5.encendida = True; ver('elegir'); assert m.ps5['consolas'][0]['nombre'] == 'PS5-PRUEBA'
m.usar_consola('10.0.0.5'); ps5.reposo = True; ps5.modulo = False; ver('reposo'); ps5.encendida = False; ver('apagada')
ps5.encendida, ps5.reposo, ps5.jailbreak = True, False, False; ver('sin_jailbreak'); assert ps5.inyecciones == 0
ps5.jailbreak = True; ver('leyendo'); assert ps5.inyecciones == 1; ok('espera el jailbreak y mete el módulo solo')
ps5.juego = True; ver('jugando'); assert not m.partidas['ps5']; ps5.juego = False; m._ultimo_ftp = 0; ver('lista'); assert len(m.partidas['ps5']) == 4; ok('espera a que cierres el juego y lee las partidas')
ps5.ip = '10.0.0.77'; ver('lista'); assert m.c['ps5_ip'] == '10.0.0.77'; ok('la sigue si cambia de IP')
m.c['auto_modulo'] = False; ps5.modulo = False; ver('sin_modulo'); assert ps5.inyecciones == 1; m.inyectar(); m.c['auto_modulo'] = True; ver('lista'); ok('sin el modo automático no mete nada por su cuenta')

# --- qué propone
m.mirar_pc(); s = m.sugerencia(); pc = {p.slot: p for p in m.partidas['pc']}; ps = {p.slot: p for p in m.partidas['ps5']}
assert s['sentido'] == 'pc_ps5' and (s['pc'], s['ps5_destino'], s['pc_destino']) == ('SARC0002', 'SARC0003', 'SARC0002'), s; ok('propone el sentido y las ranuras')
AJENAS = ('SARC0001~', 'SARC0003~', 'Player', 'Settings'); ajenas, todo = huella(*AJENAS), huella('')
A = ({'lado': 'pc', 'slot': 'SARC0002'}, {'lado': 'ps5', 'slot': 'SARC0003'}, True); B = ({'lado': 'ps5', 'slot': 'SARC0003'}, {'lado': 'pc', 'slot': 'SARC0002'}, True)

# --- lo que no debe hacer
ps5.juego_pc = True; falla('abierto en el PC', m.plan, *A); falla('abierto en el PC', m.plan, *B); ps5.juego_pc = False
ps5.juego = True; falla('abierto en la PS5', m.plan, *A); ps5.juego = False
falla('protegida', m.plan, B[0], {'lado': 'pc', 'slot': 'SARC0003'}, False); falla('no existe', m.plan, A[0], {'lado': 'ps5', 'slot': 'SARC0009'}, False)
falla('Elige', m.plan, A[0], {'lado': 'pc', 'slot': '..\\x'}, False); falla('caducado', m.ejecutar, 'nada')
r = m.plan(*A); ps5.juego = True; falla('abierto en la PS5', m.ejecutar, r['id']); ps5.juego = False
r = m.plan(*A); guardado = ps5.partidas['sdimg_SAVEDATASARC0003']['paquete']
ps5.partidas['sdimg_SAVEDATASARC0003'].update(paquete=ps5.partidas['sdimg_SAVEDATASARC0001']['paquete'].replace(b'SARC0001', b'SARC0003'), mtime=9)
try: m.ejecutar(r['id']); raise SystemExit('debía parar')
except Exception as e: assert not isinstance(e, SystemExit)
ps5.partidas['sdimg_SAVEDATASARC0003'].update(paquete=guardado, mtime=1); assert huella('') == todo; ok('se niega: juego abierto, ranura protegida, inexistente, o si algo cambió')
ps5.romper = True; r = m.plan(*A); falla('no quedó como debía', m.ejecutar, r['id']); ps5.romper = False; ok('detecta un envío que no llegó')

# --- PC -> PS5
otras = {n: p['paquete'] for n, p in ps5.partidas.items() if n[-4:] in ('0000', '0001')}; r = m.plan(*A); assert [d['slot'] for d in r['destinos']] == ['SARC0003', 'SARC0015'] and not r['ojo'], r
pasos = []; m.ejecutar(r['id'], pasos.append); n = {p.slot: p for p in m.partidas['ps5']}
for q in ('SARC0003', 'SARC0015'): assert (n[q].huella, n[q].titulo, round(n[q].porcentaje, 2)) == (pc['SARC0002'].huella, pc['SARC0002'].titulo, round(pc['SARC0002'].porcentaje, 2))
assert len(n['SARC0015'].crudo) == X.PS5_AUTOSAVE_SIZE and huella('') == todo and otras == {k: ps5.partidas[k]['paquete'] for k in otras}
assert m.plan(*A)['igual'] and m.sugerencia()['sentido'] == 'igual'; ok('PC -> PS5: ranura y autoguardado, y nada más')

# --- deshacer desde las copias
c = [x for x in m.copias() if x['lado'] == 'ps5']; assert {x['slot'] for x in c} == {'SARC0003', 'SARC0015'}
for x in c:
    r = m.plan({'lado': 'copia', 'slot': x['id']}, {'lado': 'ps5', 'slot': x['slot']}, False)
    if not r['igual']: m.ejecutar(r['id'])
n = {p.slot: p for p in m.partidas['ps5']}; assert all(n[q].huella == ps[q].huella for q in n); ok('restaurar una copia deja la PS5 como estaba')
falla('ya no está', m._leer_copia, '../config.json')

# --- PS5 -> PC
r = m.plan(*B); assert len(r['ojo']) == 1 and 'más progreso' in r['ojo'][0] or 'más nueva' in ' '.join(r['ojo']), r; ok('avisa si vas a perder progreso')
m.ejecutar(r['id']); g = {p.slot: p for p in m.partidas['pc']}; assert g['SARC0002'].huella == g['SARC0015'].huella == ps['SARC0003'].huella and huella(*AJENAS) == ajenas; ok('PS5 -> PC: las protegidas siguen idénticas')
r = m.plan(B[0], {'lado': 'pc', 'slot': 'SARC0007'}, False); assert r['destinos'][0]['nueva']; m.ejecutar(r['id']); assert m.leer_pc('SARC0007').huella == ps['SARC0003'].huella; ok('puede crear una ranura nueva en el PC')
x = next(x for x in m.copias() if x['lado'] == 'pc' and x['slot'] == 'SARC0002'); r = m.plan({'lado': 'copia', 'slot': x['id']}, {'lado': 'pc', 'slot': 'SARC0002'}, False); m.ejecutar(r['id'])
assert m.leer_pc('SARC0002').huella == pc['SARC0002'].huella; ok('restaurar una copia deja el PC como estaba')

# --- archivos sueltos y el autoguardado de otra persona
f = tmp/'suelta'; f.write_bytes(pc['SARC0003'].crudo); a = m.abrir_archivo(f); r = m.plan({'lado': 'archivo', 'slot': a['slot']}, {'lado': 'pc', 'slot': 'SARC0008'}, False); m.ejecutar(r['id']); assert m.leer_pc('SARC0008').huella == pc['SARC0003'].huella
f.write_bytes(b'nada'); falla('no es una partida', m.abrir_archivo, f); ok('abre una partida suelta')
l = m._lugar(); o = pc['SARC0003']; V.write_slot(motor.Path(l['raiz']), V.provider_rel(motor.Path(l['raiz']), motor.Path(l['ruta'])), 'SARC0015', P.newest(motor.contenedor(o, 'SARC0015', X.XBOX, m.claves), o.datos, m.claves), tmp/'c2')
m.mirar_pc(); assert next(p for p in m.partidas['pc'] if p.slot == 'SARC0015').huella == o.huella and m.sugerencia()['pc'] != 'SARC0015' and any('otra partida' in t for t in m.plan(*B)['ojo']); ok('un autoguardado de otra persona ni se propone ni se pisa sin avisar')

# --- una partida vieja recién copiada no pasa por la más nueva
v = {'lado': 'ps5', 'slot': 'SARC0000'}; r = m.plan(v, {'lado': 'pc', 'slot': 'SARC0004'}, False); m.ejecutar(r['id']); x = m.leer_pc('SARC0004')
assert x.hora > ps['SARC0000'].hora == m.hora(x) and m.sugerencia()['pc'] == 'SARC0002', m.sugerencia()
q = m.sugerencia()['va_con']; assert q['pc']['SARC0004'] == 'SARC0000' and q['ps5']['SARC0000'] == 'SARC0004' and q['pc']['SARC0007'] == 'SARC0003' and q['ps5']['SARC0003'] == 'SARC0007', (q, m.c['parejas'])   # la 7 fue la última que recibió la 3
n2 = motor.Motor(tmp/'datos', vigilar=False); assert n2.hora(x) == m.hora(x) and n2.c['parejas'] == m.c['parejas']; ok('recuerda cuándo se jugó cada una y qué ranuras van juntas')

# --- una ranura que no se puede leer no es una ranura vacía
roto = motor.Path(m._lugar()['ruta'])/P.container_folder('SARC0010')/'v1'; roto.mkdir(parents=True); (roto/'0').write_bytes(b'basura'); m.mirar_pc(); e = m.estado()
assert 'Ranura 10' in e['pc']['error'] and 'SARC0010' not in [x['slot'] for x in e['pc']['libres']] and 'SARC0011' in [x['slot'] for x in e['pc']['libres']]
try: m.plan({'lado': 'pc', 'slot': 'SARC0002'}, {'lado': 'pc', 'slot': 'SARC0010'}, False); raise SystemExit('debía negarse')
except (V.VodkaError, X.XboxSaveError, OSError): ok('una ranura ilegible ni se ofrece como vacía ni se pisa')

# --- los dos vigilantes a la vez
import threading
fallos = []; p0 = pc['SARC0002']
def rafaga(n):
    try:
        for i in range(60): m._apuntar_hora(p0._replace(huella='%02d%03d' % (n, i) + p0.huella)); m.guardar(); m._cache.clear() if i % 20 == 0 else None; m.leer_pc('SARC0002')
    except Exception as e: fallos.append(repr(e))
h = [threading.Thread(target=rafaga, args=(n,)) for n in range(4)]; [x.start() for x in h]; [x.join() for x in h]
assert not fallos and 'No se pudo' not in (tmp/'datos/registro.txt').read_text('utf-8'), fallos; ok('leer los dos lados a la vez no falla')

# --- una protegida que se borró se puede recuperar
r = m.plan({'lado': 'pc', 'slot': 'SARC0002'}, {'lado': 'pc', 'slot': 'SARC0012'}, False); m.ejecutar(r['id']); m.proteger('pc', 'SARC0012', True)
r = m.plan({'lado': 'ps5', 'slot': 'SARC0000'}, {'lado': 'pc', 'slot': 'SARC0013'}, False); m.ejecutar(r['id']); falla('protegida', m.plan, {'lado': 'pc', 'slot': 'SARC0013'}, {'lado': 'pc', 'slot': 'SARC0012'}, False)
shutil.rmtree(motor.Path(m._lugar()['ruta'])/P.container_folder('SARC0012')); r = m.plan({'lado': 'pc', 'slot': 'SARC0002'}, {'lado': 'pc', 'slot': 'SARC0012'}, False); m.ejecutar(r['id'])
assert m.leer_pc('SARC0012').huella == m.leer_pc('SARC0002').huella and m.protegida('pc', 'SARC0012'); ok('una ranura protegida que se borró se puede recuperar, y sigue protegida')

# --- en inglés: los mensajes, los nombres y el título que verá el juego
import textos
textos.usar('en'); falla('is protected', m.plan, {'lado': 'pc', 'slot': 'SARC0013'}, {'lado': 'pc', 'slot': 'SARC0003'}, False); assert m.ficha(p0)['ranura'] == 'Slot 2' and m.ficha(p0)['fecha'][3:6].isalpha()
cab = lambda p, s: X.parse_header(motor.contenedor(p, s, X.XBOX, m.claves)).title
assert cab(p0, 'SARC0015') == '(Autosave) ' + p0.titulo; textos.usar('es'); assert cab(p0, 'SARC0015') == '(Autoguardado) ' + p0.titulo
fr = bytearray(P.retarget(p0.crudo, 'SARC0015')); t = '(Sauvegarde auto) Titre'.encode('utf-16-le'); fr[X.OFF_TITLE:X.OFF_SLOT] = t.ljust(X.OFF_SLOT - X.OFF_TITLE, b'\0'); motor.struct.pack_into('<I', fr, X.OFF_CHECKSUM, X.header_checksum(bytes(fr)))
fr = X.encode(p0.datos, bytes(fr), m.claves, X.XBOX); q = motor._partida('pc', 'SARC0015', p0.datos, fr); assert q.titulo == 'Titre' and cab(q, 'SARC0004') == 'Titre' and cab(q, 'SARC0015') == '(Sauvegarde auto) Titre'; ok('en inglés, y respeta el idioma en que el juego puso el título')
print('TODO BIEN')
