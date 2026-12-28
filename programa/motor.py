# Save Fuga - Copyright (C) 2026 JeisonCadenaC (https://github.com/JeisonCadenaC/save-fuga)
# GPL v3 con los términos adicionales de NOTICE. Sin garantía.
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
"""Lleva partidas de GTA VI entre un PC (Vodka) y una PS5 con jailbreak."""
import concurrent.futures, ftplib, hashlib, json, os, re, shutil, socket, struct, subprocess, sys, threading, time, urllib.request, uuid, zipfile
from collections import namedtuple
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / 'motor_sg'))
import jbps5 as J, platforms as P, vodka as V, xboxsave as X
import textos
from textos import T

# Save Garage solo conoce vodka.exe; Vodka Continued y su motor nativo se llaman de otra forma.
V.RUNTIME_EXES = ('vodka.exe', 'larp.exe', 'vodka-continued.exe', 'vodka-native.exe', 'hustler.exe', 'game_scarlett_master.exe')

MODULO, ELFLDR, PAYLOADS, FTP, DDP = J.DEFAULT_PORT, J.DEFAULT_ELFLDR_PORT, J.DEFAULT_PLDMGR_PORT, 2121, 9302

# Lo que hace falta y no es nuestro. Se descarga de su sitio, de una versión fija, y solo se usa si su huella coincide.
PIEZAS = {
    'claves': {'nombre': 'Claves de guardado', 'para': 'GTA VI cifra sus partidas. Con esto se pueden leer y volver a cerrar.', 'kb': 32,
               'de': 'alfizari/GTA-6-Save-decrypt', 'url': X.KEYS_SOURCE_URL, 'sha256': X.KEYS_SOURCE_SHA256},
    'modulo': {'nombre': 'Módulo para la PS5', 'para': 'Se carga en tu consola tras el jailbreak y lee y escribe las partidas.', 'kb': 206,
               'de': 'chewlord76/save-garage-jb-ps5 v1.68.6',
               'url': 'https://github.com/chewlord76/save-garage-jb-ps5/releases/download/v1.68.6/savegarage-jb-ps5.elf',
               'sha256': 'cf7dfa5d2c50121e3cafaa51ceeb08a2d9dd2a8ffc3f7286d3a21d11087cf0c4'},
}
MAX_PIEZA = 4 * 2**20
AUTO = X.AUTOSAVE_SLOT
RANURAS = ['SARC%04d' % n for n in range(15)]
MARGEN = 5.0            # puntos que un autoguardado puede ir por detrás sin parecer de otra persona
COPIAS_PS5 = 30         # las de la PS5 pesan de 16 a 40 MB cada una

Partida = namedtuple('Partida', 'lado slot titulo hora porcentaje datos huella crudo extra')


class Fallo(Exception):
    """Un problema que se le puede contar al usuario tal cual."""


def fecha(t):
    return time.strftime('%d/%m/%Y %H:%M' if textos.idioma == 'es' else '%d %b %Y %H:%M', time.localtime(t))


def nombre_ranura(slot):
    return T('Autoguardado') if slot == AUTO else T('Ranura %d') % int(slot[4:])


def _prefijo(h):
    """El «(Autoguardado) » que el juego pone delante del título, en el idioma que esté."""
    m = re.match(r'\((?:Autoguardado|Autosave)\) ' if not h.autosave else r'\([^()]{4,40}\) ', h.title)
    return m.group() if m else ''


def _titulo(h):
    return h.title[len(_prefijo(h)):]


def _partida(lado, slot, datos, crudo, extra=None):
    h = X.parse_header(crudo)
    return Partida(lado, slot, _titulo(h), h.time, h.percent, bytes(datos), hashlib.sha256(bytes(datos)).hexdigest(), bytes(crudo), extra)


def contenedor(origen, slot, version, claves):
    """Los datos de origen para la ranura slot, con su mismo título, porcentaje y misión."""
    cab = bytearray(P.retarget(origen.crudo, slot))
    titulo = ((_prefijo(X.parse_header(origen.crudo)) or T('(Autoguardado) ') if slot == AUTO else '') + origen.titulo).encode('utf-16-le')[:254]
    cab[X.OFF_TITLE:X.OFF_SLOT] = titulo.ljust(X.OFF_SLOT - X.OFF_TITLE, b'\0')
    struct.pack_into('<I', cab, X.OFF_CHECKSUM, X.header_checksum(bytes(cab)))
    return X.encode(origen.datos, bytes(cab), claves, version)


def puerto_abierto(ip, puerto, espera=1.5):
    try:
        socket.create_connection((ip, puerto), espera).close()
        return True
    except OSError:
        return False


def _mis_ips():
    try:
        return [i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not i[4][0].startswith(('127.', '169.254.'))]
    except OSError:
        return []


def descubrir(ips=(), espera=1.0):
    """Las consolas que contestan al protocolo con el que la app de PlayStation las encuentra: {ip: datos}."""
    pregunta, fuera, sockets = b'SRCH * HTTP/1.1\ndevice-discovery-protocol-version:00030010\n\0', {}, []
    for mia in ([''] if ips else _mis_ips() or ['']):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.setblocking(False)
        try:
            s.bind((mia, 0))
            for d in ips or ('255.255.255.255', (mia.rsplit('.', 1)[0] + '.255') if mia else '255.255.255.255'):
                s.sendto(pregunta, (d, DDP))
            sockets.append(s)
        except OSError:
            s.close()
    fin = time.time() + espera
    while time.time() < fin and sockets and not (ips and len(fuera) >= len(ips)):
        for s in sockets:
            try:
                b, (ip, _) = s.recvfrom(4096)
            except OSError:
                continue
            lineas = b.decode('utf-8', 'replace').split('\n')
            c = dict(x.split(':', 1) for x in lineas[1:] if ':' in x)
            if c.get('host-type', '').strip().upper() in ('PS5', 'PS4'):
                v = c.get('system-version', '').strip()
                fuera[ip] = {'ip': ip, 'nombre': c.get('host-name', '').strip() or 'PS5', 'tipo': c['host-type'].strip().upper(),
                             'encendida': ' 200' in lineas[0], 'version': '%d.%s' % (int(v[:2]), v[2:4]) if v[:4].isdigit() else '',
                             'id': hashlib.sha256(c.get('host-id', ip).strip().encode()).hexdigest()[:16]}
        time.sleep(0.03)
    for s in sockets:
        s.close()
    return fuera


def bajar(url):
    """Los bytes de url. Si Python no puede (Windows aún no tiene cargado el certificado), prueba con el curl de Windows."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'save-fuga'}), timeout=30) as r:
            return r.read(MAX_PIEZA + 1)
    except OSError:
        r = subprocess.run([os.path.expandvars(r'%SystemRoot%\System32\curl.exe'), '-sSfL', '--proto-redir', '=https', '--max-time', '60',
                            '--max-filesize', str(MAX_PIEZA), url], capture_output=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if r.returncode:
            raise OSError(r.stderr.decode('utf-8', 'replace').strip() or 'curl %d' % r.returncode) from None
        return r.stdout


class Motor:
    def __init__(self, datos, vigilar=True):
        self.datos = Path(datos)
        self.datos.mkdir(parents=True, exist_ok=True)
        self.c = {'ps5_ip': '', 'ps5_id': '', 'ps5_nombre': '', 'ps5_usuario': '', 'pc_carpeta': '', 'pc_otras': [], 'auto_modulo': True,
                  'protegidas': [], 'parejas': {}, 'idioma': ''}
        try:
            self.c.update(json.loads((self.datos / 'config.json').read_text('utf-8')))
        except FileNotFoundError:
            pass
        except ValueError:
            shutil.copy(self.datos / 'config.json', self.datos / 'config-ilegible.json')
        self.c.pop('pareja', None)              # la versión 2 recordaba una sola, y podía mezclar dos envíos
        try:
            self.jugadas = json.loads((self.datos / 'jugadas.json').read_text('utf-8'))
        except (OSError, ValueError):
            self.jugadas = {}
        self.pluma = threading.Lock()           # los dos vigilantes escriben en datos
        textos.usar(self.c['idioma'])
        self.turno = threading.RLock()          # una sola conversación con la PS5 a la vez
        self.tarea = {'n': 0, 'activa': False, 'titulo': '', 'pasos': [], 'ok': None, 'texto': ''}
        self.ps5 = {'fase': 'buscando', 'nombre': self.c['ps5_nombre'], 'ip': self.c['ps5_ip'], 'version': '', 'jailbreak': None,
                    'modulo': False, 'juego': None, 'consolas': [], 'usuarios': [], 'error': ''}
        self.pc = {'fase': 'leyendo', 'juego': None, 'error': ''}
        self.partidas = {'pc': [], 'ps5': []}
        self._cache, self._planes, self._elfs, self._archivos = {}, {}, {}, {}
        self._vuelta_ps5 = self._ultimo_intento = self._ultimo_ftp = self._ultimo_elf = 0
        self._leer_ya = threading.Event()
        self._fin = threading.Event()
        self.claves = self._buscar_claves()
        if vigilar:
            threading.Thread(target=self._bucle, args=(self.mirar_pc, 3), daemon=True).start()
            threading.Thread(target=self._bucle, args=(self.mirar_ps5, 4), daemon=True).start()

    # ---------------------------------------------------------------- piezas comunes
    def _escribir(self, nombre, d):
        with self.pluma:
            t = self.datos / (nombre + '.tmp')
            t.write_text(json.dumps(d, indent=2, ensure_ascii=False), 'utf-8')
            os.replace(t, self.datos / nombre)

    def guardar(self):
        self._escribir('config.json', self.c)

    def _apuntar_hora(self, p):
        """Una copia lleva la hora en que se copió, para que el juego la abra primero. Aquí se recuerda cuándo se jugó."""
        k = p.huella[:24]
        if self.jugadas.get(k, p.hora + 1) > p.hora:
            self.jugadas[k] = p.hora
            try:
                self._escribir('jugadas.json', dict(list(self.jugadas.copy().items())[-600:]))
            except OSError as e:                # solo es un recuerdo: no impide leer la partida
                self.anotar(T('No se pudo guardar jugadas.json: %s') % e)
        return p

    def hora(self, p):
        return min(p.hora, self.jugadas.get(p.huella[:24], p.hora))

    def anotar(self, texto):
        with open(self.datos / 'registro.txt', 'a', encoding='utf-8') as f:
            f.write('%s  %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), texto.replace('\n', ' ')))

    def _bucle(self, mirar, cada):
        while not self._fin.is_set():
            try:
                mirar()
            except Exception as e:
                self.anotar('Vigilante: %s: %s' % (type(e).__name__, e))
            self._fin.wait(cada)

    def _buscar_claves(self):
        for f in (self.datos / 'claves.json', Path(os.path.expandvars(r'%LOCALAPPDATA%\SaveGarage\xbox\keys.json'))):
            try:
                return X.parse_keys(f.read_bytes())
            except (OSError, X.XboxSaveError):
                continue
        return None

    def poner_claves(self, ruta):
        try:
            self.claves = X.parse_keys(Path(ruta).read_bytes())
        except (OSError, X.XboxSaveError):
            raise Fallo(T('Ese archivo no tiene las claves de guardado de GTA VI.')) from None
        (self.datos / 'claves.json').write_text(X.keys_json(self.claves), 'utf-8')
        self._cache.clear()

    # ---------------------------------------------------------------- lo que hay que descargar
    @property
    def modulo(self):
        return self.datos / 'piezas/savegarage-jb-ps5.elf'

    def _modulo_bueno(self):
        try:
            return hashlib.sha256(self.modulo.read_bytes()).hexdigest() == PIEZAS['modulo']['sha256']
        except OSError:
            return False

    def faltan(self):
        return ([] if self.claves else ['claves']) + ([] if self._modulo_bueno() else ['modulo'])

    def descargar(self, paso=lambda t: None):
        for k in self.faltan():
            z = dict(PIEZAS[k], nombre=T(PIEZAS[k]['nombre']))
            paso(T('Descargando: %s (%s)') % (z['nombre'], z['de']))
            try:
                b = bajar(z['url'])
            except OSError as e:
                self.anotar(T('Descarga de %s: %s') % (k, e))
                raise Fallo(T('No he podido descargar: %s.\nComprueba tu conexión y vuelve a intentarlo.') % z['nombre']) from None
            if hashlib.sha256(b).hexdigest() != z['sha256']:
                raise Fallo(T('%s: lo descargado no es lo que esperaba, así que no lo uso.\nBusca una versión nueva de Save Fuga.') % z['nombre'])
            if k == 'claves':       # se leen cuatro valores del texto; el archivo no se ejecuta ni se guarda
                self.claves = X.parse_keys(b)
                (self.datos / 'claves.json').write_text(X.keys_json(self.claves), 'utf-8')
                self._cache.clear()
            else:
                self.modulo.parent.mkdir(exist_ok=True)
                t = self.modulo.with_suffix('.tmp')
                t.write_bytes(b)
                os.replace(t, self.modulo)
        paso(T('Comprobado'))
        self._ultimo_intento = self._ultimo_elf = 0
        return T('Ya está todo. No hace falta volver a descargarlo.')

    def protegida(self, lado, slot):
        return '%s:%s' % (lado, slot) in self.c['protegidas']

    def proteger(self, lado, slot, si):
        k = '%s:%s' % (lado, slot)
        self.c['protegidas'] = sorted(set(self.c['protegidas']) - {k} | ({k} if si else set()))
        self.guardar()

    # ---------------------------------------------------------------- PC
    def lugares(self):
        """Las carpetas de partidas de Vodka de este PC, la más reciente primero."""
        vistos, fuera = set(), []
        for ruta in [r for r, _ in V.candidates()] + self.c['pc_otras']:
            raiz = V.data_root(ruta)
            for prov in V.providers(raiz) if raiz else []:
                k = os.path.normcase(str(prov))
                huecos = [d for d in prov.iterdir() if d.is_dir() and d.name.startswith('SARC')]
                if k in vistos or not huecos:
                    continue
                vistos.add(k)
                fuera.append({'id': hashlib.sha256(k.encode()).hexdigest()[:12], 'ruta': str(prov), 'raiz': str(raiz), 'n': len(huecos),
                              'hora': max(d.stat().st_mtime for d in huecos)})
        return sorted(fuera, key=lambda x: -x['hora'])

    def _lugar(self):
        todos = self.lugares()
        elegido = [l for l in todos if l['ruta'] == self.c['pc_carpeta']] or todos[:1]
        return elegido[0] if elegido else None

    def usar_carpeta(self, ruta):
        """Una carpeta elegida a mano: la de datos, una superior o la de partidas."""
        raiz = V.data_root(ruta)
        if not raiz or not V.providers(raiz):
            raise Fallo(T('En esa carpeta no hay partidas de Vodka.\nElige la carpeta «data» de Vodka o una que la contenga.'))
        if str(raiz) not in self.c['pc_otras']:
            self.c['pc_otras'].append(str(raiz))
        self.c['pc_carpeta'] = next(l['ruta'] for l in self.lugares() if Path(l['raiz']) == Path(raiz))
        self.guardar()

    def leer_pc(self, slot, lugar=None):
        lugar = lugar or self._lugar()
        if not lugar:
            raise Fallo(T('No encuentro las partidas de Vodka en este PC.'))
        carpeta = Path(lugar['ruta']) / P.container_folder(slot)
        v = V.current(carpeta) if carpeta.is_dir() else None
        if v is None:
            return None
        k = ('pc', str(v['dir']), (v['dir'] / '0').stat().st_mtime_ns)
        p = self._cache.get(k)
        if not p:
            crudo = (v['dir'] / '0').read_bytes()
            p = self._cache[k] = self._apuntar_hora(_partida('pc', slot, X.decode(crudo, self._con_claves())[0], crudo, {'ruta': str(v['dir'])}))
        return p

    def _con_claves(self):
        if not self.claves:
            raise Fallo(T('Faltan las claves de guardado. Descárgalas desde Partidas.'))
        return self.claves

    def mirar_pc(self):
        self.pc['juego'] = V.running()
        lugar = self._lugar()
        self.pc['lugar'] = lugar
        if not lugar or not self.claves:
            self.pc['fase'] = 'sin_claves' if lugar else 'sin_carpeta'
            self.partidas['pc'] = []
            return
        lista, malas = [], []
        for slot in RANURAS + [AUTO]:
            if not (Path(lugar['ruta']) / P.container_folder(slot)).is_dir():
                continue
            try:
                p = self.leer_pc(slot, lugar)
                lista += [p] if p else []
            except (X.XboxSaveError, OSError) as e:
                malas.append('%s (%s)' % (nombre_ranura(slot), getattr(e, 'code', type(e).__name__)))
        self.partidas['pc'] = lista
        self.pc.update(fase='lista', error=T('No se puede leer: ') + ', '.join(malas) if malas else '')

    # ---------------------------------------------------------------- PS5
    def buscar_a_fondo(self):
        """Para redes donde la consola no contesta al descubrimiento: mira quién tiene abiertos los puertos del jailbreak."""
        bases = {i.rsplit('.', 1)[0] for i in _mis_ips()}
        ips = ['%s.%d' % (b, n) for b in bases for n in range(1, 255)]
        with concurrent.futures.ThreadPoolExecutor(96) as ex:
            si = list(ex.map(lambda i: puerto_abierto(i, MODULO, 0.8) or puerto_abierto(i, ELFLDR, 0.8), ips))
        return [ip for ip, ok in zip(ips, si) if ok]

    def usar_consola(self, ip):
        ip = ip.strip()
        if not J.valid_host(ip):
            raise Fallo(T('Esa dirección no es válida.'))
        c = descubrir([ip]).get(ip) or {'ip': ip, 'id': '', 'nombre': 'PS5'}
        if c.get('tipo') == 'PS4':
            raise Fallo(T('Esa consola es una PS4.'))
        self.c.update(ps5_ip=ip, ps5_id=c['id'], ps5_nombre=c['nombre'], ps5_usuario='')
        self.guardar()
        self.partidas['ps5'] = []
        self._ultimo_elf = self._ultimo_intento = 0
        self.ps5.update(fase='buscando', ip=ip, nombre=c['nombre'], consolas=[], usuarios=[], modulo=False, jailbreak=None, juego=None, error='')

    def olvidar_consola(self):
        self.c.update(ps5_ip='', ps5_id='', ps5_nombre='', ps5_usuario='')
        self.guardar()
        self.partidas['ps5'] = []
        self.ps5.update(fase='buscando', ip='', nombre='', modulo=False, jailbreak=None, juego=None, error='')

    def mirar_ps5(self):
        if self.tarea['activa']:
            return
        with self.turno:
            self._mirar_ps5()

    def _mirar_ps5(self):
        p, ip = self.ps5, self.c['ps5_ip']
        if not ip:
            p['consolas'] = [c for c in descubrir().values() if c['tipo'] == 'PS5']
            p['fase'] = 'elegir' if p['consolas'] else 'buscando'
            return
        c = descubrir([ip], 0.8).get(ip)
        if not c or (self.c['ps5_id'] and c['id'] != self.c['ps5_id']):
            # La misma consola puede haber cambiado de dirección.
            otra = next((x for x in descubrir().values() if self.c['ps5_id'] and x['id'] == self.c['ps5_id']), None)
            if otra:
                self.c['ps5_ip'] = p['ip'] = ip = otra['ip']
                self.guardar()
                c = otra
        try:
            salud = J.health(ip, MODULO)
        except J.JbPs5Error:
            salud = None
        if not salud and (not c or not c['encendida']):
            p.update(fase='reposo' if c else 'apagada', modulo=False, jailbreak=None, juego=None)
            return
        if c:
            p.update(nombre=c['nombre'], version=c['version'])
        if not salud:
            p['modulo'] = False
            # El cargador toma cada conexión por un envío: no se le llama más de lo necesario.
            if time.time() - self._ultimo_elf < 10:
                return
            self._ultimo_elf = time.time()
            p['jailbreak'] = puerto_abierto(ip, ELFLDR) or puerto_abierto(ip, PAYLOADS)
            if not p['jailbreak']:
                p.update(fase='sin_jailbreak', juego=None)
            elif self.c['auto_modulo'] and self._modulo_bueno() and time.time() - self._ultimo_intento > 45:
                self.inyectar()
            elif p['fase'] != 'error':
                p['fase'] = 'sin_modulo'
            return
        p.update(modulo=True, jailbreak=True, error='')
        if p['juego'] is None or time.time() - self._ultimo_ftp > 6:
            self._ultimo_ftp = time.time()
            p['juego'] = self.juego_ps5()
        if p['juego']:
            p['fase'] = 'jugando'            # sus partidas están en uso: se leen al cerrarlo
            return
        self._leer_todas(salud)
        p['fase'] = 'lista'

    def inyectar(self):
        """Carga el módulo que lee y escribe partidas. Hay que hacerlo una vez por jailbreak."""
        if not self._modulo_bueno():        # se comprueba cada vez: va a correr en la consola con control total
            self.ps5.update(fase='error', error=T('Falta descargar el módulo de la PS5.'))
            return
        with self.turno:
            self._ultimo_intento = time.time()
            self.ps5.update(fase='inyectando', error='')
            self.anotar(T('Cargando el módulo en la PS5'))
            try:
                J.auto_deploy(self.c['ps5_ip'], self.modulo)
            except J.JbPs5Error as e:
                self.ps5.update(fase='error', error=explicar(e))
                self.anotar(T('No se pudo cargar el módulo: %s') % e)
                return
            self.ps5.update(modulo=True, jailbreak=True, fase='leyendo')

    def _titulos(self):
        return {s['titleId'] for s in self._cuentas} if getattr(self, '_cuentas', None) else {'PPSA01547'}

    def juego_ps5(self):
        """True o False: si GTA VI está abierto en la PS5. None si no se puede saber (su FTP no está activo)."""
        lineas = []
        try:
            with ftplib.FTP(timeout=5) as f:
                f.connect(self.c['ps5_ip'], FTP)
                f.login()
                f.retrlines('LIST /mnt/sandbox', lineas.append)
        except (OSError, EOFError, ftplib.Error):
            return None
        return any(x.split()[-1].split('_')[0] in self._titulos() for x in lineas) if lineas else None

    def _historia(self, salud=None):
        """Las ranuras de GTA VI del usuario elegido: {slot: datos de la lista}."""
        self._cuentas = [s for s in J.list_saves(self.c['ps5_ip'], MODULO) if s.get('isStory') or s.get('isAutosave')]
        us = sorted({s['uid'] for s in self._cuentas})
        self.ps5['usuarios'] = us
        activo = (salud or {}).get('foregroundUser') or self.ps5.get('activo')
        self.ps5['activo'] = activo
        if self.c['ps5_usuario'] not in us:
            self.c['ps5_usuario'] = activo if activo in us else (us[0] if us else '')
        return {(AUTO if s.get('isAutosave') else s['saveName'][-8:]): s for s in self._cuentas if s['uid'] == self.c['ps5_usuario']}

    def leer_ps5(self, slot, info):
        k = ('ps5', info['path'], info['size'], info['mtime'], self._vuelta_ps5)
        p = self._cache.get(k)
        if not p:
            paquete = J.pull_bundle(self.c['ps5_ip'], MODULO, info['path'])
            r = J.extract_save_from_bundle(paquete, info['saveName'], self._con_claves())
            if not r['tagOk']:
                raise Fallo(T('Una partida de la PS5 parece dañada: %s') % nombre_ranura(slot))
            p = self._cache[k] = self._apuntar_hora(_partida('ps5', slot, r['jsav'], r['rawSave'],
                                                         {'info': info, 'paquete': paquete, 'inner': r['inner'], 'ruta': info['path']}))
        return p

    def _leer_todas(self, salud=None):
        if not self.claves:
            return
        lista, malas = [], []
        for slot, info in sorted(self._historia(salud).items()):
            try:
                lista.append(self.leer_ps5(slot, info))
            except (J.JbPs5Error, X.XboxSaveError, Fallo) as e:
                malas.append('%s (%s)' % (nombre_ranura(slot), getattr(e, 'code', T('dañada'))))
        self.partidas['ps5'] = lista
        self.ps5['error'] = T('No se puede leer: ') + ', '.join(malas) if malas else ''
        vivas = {id(p) for l in self.partidas.values() for p in l}
        for k in [k for k, v in self._cache.copy().items() if k[0] == 'ps5' and id(v) not in vivas]:
            self._cache.pop(k, None)

    # ---------------------------------------------------------------- qué proponer
    def _ajena(self, lado, p):
        """Un autoguardado muy por detrás de la partida con la que se trabaja es de otra persona o de otra partida."""
        if p.slot != AUTO:
            return False
        ref = max((m for m in self.partidas[lado] if m.slot != AUTO and not self.protegida(lado, m.slot)), key=self.hora, default=None)
        return bool(ref) and p.porcentaje < ref.porcentaje - MARGEN

    def _candidatas(self, lado):
        return [p for p in self.partidas[lado] if not self.protegida(lado, p.slot) and not self._ajena(lado, p)]

    def _destino(self, lado, origen):
        """Dónde iría origen en el otro lado: la ranura con la que ya se emparejó, la que tenga la misma partida o la última."""
        manuales = [p for p in self._candidatas(lado) if p.slot != AUTO]
        if not origen:
            return max(manuales, key=self.hora, default=None)
        slot = origen.slot
        if slot == AUTO:
            slot = getattr(max((p for p in self._candidatas(origen.lado) if p.slot != AUTO), key=self.hora, default=None), 'slot', '')
        par = self.c['parejas'].get(slot) if lado == 'ps5' else next((a for a, b in self.c['parejas'].items() if b == slot), None)
        return (next((p for p in manuales if p.slot == par), None) or next((p for p in manuales if p.huella == origen.huella), None)
                or next((p for p in manuales if p.titulo == origen.titulo), None) or max(manuales, key=self.hora, default=None))

    def _ultima(self, lado):
        todas = self._candidatas(lado)
        u = max(todas, key=self.hora, default=None)
        # Si la misma partida está también en una ranura normal, mejor esa que el autoguardado.
        return next((p for p in todas if p.huella == u.huella and p.slot != AUTO), u) if u else None

    def sugerencia(self):
        pc, ps5 = self._ultima('pc'), self._ultima('ps5')
        fuera = {'pc': pc.slot if pc else None, 'ps5': ps5.slot if ps5 else None,
                 'pc_destino': getattr(self._destino('pc', ps5), 'slot', None), 'ps5_destino': getattr(self._destino('ps5', pc), 'slot', None), 'sentido': None, 'texto': '',
                 'va_con': {l: {p.slot: getattr(self._destino(o, p), 'slot', None) for p in self.partidas[l]} for l, o in (('pc', 'ps5'), ('ps5', 'pc'))}}
        if pc and ps5:
            if pc.huella == ps5.huella:
                fuera.update(sentido='igual', texto=T('Los dos tienen la misma partida'))
            elif self.hora(pc) > self.hora(ps5):
                fuera.update(sentido='pc_ps5', texto=T('El PC tiene la más reciente'))
            else:
                fuera.update(sentido='ps5_pc', texto=T('La PS5 tiene la más reciente'))
        return fuera

    # ---------------------------------------------------------------- transferir
    def _origen(self, lado, cual):
        if lado == 'pc':
            p = self.leer_pc(cual)
        elif lado == 'ps5':
            info = self._historia().get(cual)
            p = self.leer_ps5(cual, info) if info else None
        elif lado == 'copia':
            p = self._leer_copia(cual)
        else:
            p = self._archivos.get(cual)
        if not p:
            raise Fallo(T('Esa partida ya no está. Actualiza y vuelve a elegir.'))
        return p

    def _destinos(self, lado, slot, auto):
        if slot != AUTO and slot not in RANURAS:
            raise Fallo(T('Elige una ranura de destino.'))
        slots = [slot] + ([AUTO] if auto and slot != AUTO else [])
        if lado == 'pc':
            return [(s, self.leer_pc(s)) for s in slots]
        lista = self._historia()
        if slot not in lista:
            raise Fallo(T('En la PS5 no existe la %s. Guarda una vez en ella desde el juego y vuelve.') % nombre_ranura(slot).lower())
        return [(s, self.leer_ps5(s, lista[s])) for s in slots if s in lista]

    def _juegos_cerrados(self, lados):
        """Falla si el juego está abierto donde se va a leer o escribir. Devuelve si hubo algo que no se pudo saber."""
        if 'pc' in lados and V.running() is not False:
            raise Fallo(T('GTA VI está abierto en el PC. Ciérralo y vuelve a intentarlo.'))
        if 'ps5' not in lados:
            return False
        if not self.ps5['modulo']:
            raise Fallo(T('La PS5 todavía no está lista.'))
        abierto = self.juego_ps5()
        if abierto:
            raise Fallo(T('GTA VI está abierto en la PS5. Ciérralo del todo (botón Opciones → Cerrar juego).'))
        return abierto is None

    def plan(self, origen, destino, auto):
        """Qué se copiaría y qué se perdería, sin tocar nada. Devuelve lo que enseña la pantalla y un id para ejecutarlo."""
        lados = {origen['lado'], destino['lado']} & {'pc', 'ps5'}
        with self.turno:
            sin_saber = self._juegos_cerrados(lados)
            o = self._origen(origen['lado'], origen['slot'])
            todos = self._destinos(destino['lado'], destino['slot'], auto)
        for s, p in todos:
            if p and self.protegida(destino['lado'], s):      # si ya no está, el candado no impide recuperarla
                raise Fallo(T('%s está protegida. Quítale el candado si de verdad quieres reemplazarla.') % nombre_ranura(s))
        quedan = [(s, p) for s, p in todos if not p or p.huella != o.huella]
        if not quedan:
            return {'igual': True, 'texto': T('No hace falta: el destino ya tiene esa misma partida.')}
        ojo = []
        viejas = [p for _, p in quedan if p]
        if any(self.hora(p) > self.hora(o) for p in viejas):
            ojo.append(T('Vas a reemplazar una partida más nueva que la que copias.'))
        if any(p.porcentaje > o.porcentaje + 0.05 for p in viejas):
            ojo.append(T('Vas a reemplazar una partida con más progreso.'))
        if any(self._ajena(destino['lado'], p) for p in viejas):
            ojo.append(T('El autoguardado que vas a reemplazar parece de otra partida.'))
        if sin_saber:
            ojo.append(T('No puedo ver si GTA VI está abierto en la PS5. Ciérralo antes de seguir.'))
        pid = uuid.uuid4().hex
        self._planes = {pid: {'origen': origen, 'destino': destino, 'huella': o.huella, 'quedan': [(s, p.huella if p else None) for s, p in quedan]}}
        return {'igual': False, 'id': pid, 'origen': self.ficha(o), 'lado': destino['lado'], 'ojo': ojo,
                'destinos': [self.ficha(p) if p else {'slot': s, 'ranura': nombre_ranura(s), 'nueva': True} for s, p in quedan]}

    def ejecutar(self, pid, paso=lambda t: None):
        plan = self._planes.pop(pid, None)
        if not plan:
            raise Fallo(T('Esa operación ha caducado. Vuelve a empezar.'))
        lado, slots = plan['destino']['lado'], [s for s, _ in plan['quedan']]
        with self.turno:
            paso(T('Comprobando que nada ha cambiado'))
            self._juegos_cerrados({plan['origen']['lado'], lado} & {'pc', 'ps5'})
            o = self._origen(plan['origen']['lado'], plan['origen']['slot'])
            ahora = {s: p for s, p in self._destinos(lado, plan['destino']['slot'], AUTO in slots)}
            if o.huella != plan['huella'] or any((ahora[s].huella if ahora[s] else None) != h for s, h in plan['quedan']):
                raise Fallo(T('Alguna partida ha cambiado mientras decidías. No he tocado nada: vuelve a empezar.'))
            try:
                (self._a_pc if lado == 'pc' else self._a_ps5)(o, [(s, ahora[s]) for s in slots], paso)
            finally:
                self._vuelta_ps5 += 1
            if plan['origen']['lado'] in ('pc', 'ps5'):
                par = {plan['origen']['lado']: plan['origen']['slot'], lado: plan['destino']['slot']}
                if len(par) == 2 and AUTO not in par.values():
                    self.c['parejas'] = {a: b for a, b in self.c['parejas'].items() if b != par['ps5']} | {par['pc']: par['ps5']}
                    self.guardar()
            paso(T('Actualizando la lista'))
            self.mirar_pc()
            if lado == 'ps5':
                self._leer_todas()
        t = '%s · %.1f %%' % (o.titulo, o.porcentaje)
        if lado == 'pc':
            return T('%s\n\nYa está en el PC y comprobada. Puedes abrir Vodka.') % t
        fin = T('Pulsa «Continuar» en la PS5.') if AUTO in slots or len(ahora) > 1 else T('En la PS5 usa «Cargar partida».')
        return T('%s\n\nYa está en la PS5 y comprobada. %s\n\nEn la lista del juego puede salir con el nombre y la hora viejos hasta que vuelva a guardar.') % (t, fin)

    def _a_pc(self, o, destinos, paso):
        lugar = self._lugar()
        raiz, rel = Path(lugar['raiz']), V.provider_rel(Path(lugar['raiz']), Path(lugar['ruta']))
        listos = [(s, P.newest(contenedor(o, s, X.XBOX, self.claves), o.datos, self.claves)) for s, _ in destinos]
        for slot, asav in listos:
            paso(T('Guardando copia y escribiendo: %s') % nombre_ranura(slot))
            V.write_slot(raiz, rel, slot, asav, self.datos / 'copias/pc')
            if self.leer_pc(slot).huella != o.huella:
                raise Fallo(T('%s del PC no quedó como debía. Restaura la copia desde Copias.') % nombre_ranura(slot))

    def _a_ps5(self, o, destinos, paso):
        ip, listos = self.c['ps5_ip'], []
        paso(T('Preparando la partida para la PS5'))
        for slot, d in destinos:
            viejo, inner, nombre = d.extra['paquete'], d.extra['inner'], d.extra['info']['saveName']
            nuevo, meta = J.build_push_zip(viejo, contenedor(o, slot, X.PS5, self.claves), inner, o.datos, self.claves, raw_old_save=d.crudo)
            a, b = dict(J._bundle_entries(viejo)), dict(J._bundle_entries(nuevo))
            if meta['accountChanged'] or [n for n in set(a) | set(b) if a.get(n) != b.get(n)] != [inner]:
                raise Fallo(T('El paquete cambiaría algo más que la partida. No he escrito nada.'))
            if bytes(J.extract_save_from_bundle(nuevo, nombre, self.claves)['jsav']) != o.datos:
                raise Fallo(T('El paquete no contiene la partida correcta. No he escrito nada.'))
            listos.append((slot, d, nuevo))
        mias = {s for s, _ in destinos}
        otras = lambda: {s: (i['size'], i['mtime']) for s, i in self._historia().items() if s not in mias}
        antes = otras()
        for slot, d, nuevo in listos:
            info, que = d.extra['info'], nombre_ranura(slot)
            paso(T('Guardando copia de la PS5: %s') % que)
            J.save_immutable_backup(self.datos / 'copias/ps5', 'ps5', info['uid'], info['titleId'], info['saveName'],
                                    J.download_raw(ip, MODULO, info['path']), d.extra['paquete'])
            self._podar()
            if self.juego_ps5():
                raise Fallo(T('Se ha abierto GTA VI en la PS5. He parado antes de escribir: %s.') % que)
            paso(T('Escribiendo en la PS5: %s. No la apagues ni abras el juego') % que)
            J.push_bundle(ip, MODULO, info['path'], nuevo, confirm_overwrite=True)
            self._vuelta_ps5 += 1
            paso(T('Releyendo de la PS5 para comprobar: %s') % que)
            if self.leer_ps5(slot, info).huella != o.huella:
                raise Fallo(T('%s de la PS5 no quedó como debía. Restaura la copia desde Copias.') % que)
        if otras() != antes:
            raise Fallo(T('La partida llegó bien, pero otra ranura de la PS5 cambió mientras tanto. ¿Tenías el juego abierto?'))

    # ---------------------------------------------------------------- copias
    def _podar(self):
        zips = sorted((self.datos / 'copias/ps5').rglob('*.zip'), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in zips[COPIAS_PS5:]:
            f.unlink()

    def copias(self):
        fuera, raiz = [], self.datos / 'copias'
        for f in (raiz / 'ps5').rglob('*.zip'):
            try:
                crudo, slot = self._crudo_zip(f)
                fuera.append((f, 'ps5', slot, crudo, f.stat().st_mtime))
            except (OSError, KeyError, ValueError, zipfile.BadZipFile, X.XboxSaveError):
                continue
        for d in (raiz / 'pc').glob('*/info.json'):
            try:
                i = json.loads(d.read_text('utf-8'))
                b = d.parent / P.container_folder(i['slot']) / ('v%d' % i['version']) / '0'
                fuera.append((d.parent, 'pc', i['slot'], b.read_bytes(), i['made']))
            except (OSError, KeyError, ValueError):
                continue
        lista = []
        for ruta, lado, slot, crudo, hecha in fuera:
            try:
                h = X.parse_header(crudo)
            except X.XboxSaveError:
                continue
            lista.append({'id': ruta.relative_to(raiz).as_posix(), 'lado': lado, 'slot': slot, 'ranura': nombre_ranura(slot), 'titulo': _titulo(h),
                          'porcentaje': round(h.percent, 1), 'fecha': fecha(h.time), 'hecha': fecha(hecha), 'orden': hecha})
        return sorted(lista, key=lambda c: -c['orden'])

    @staticmethod
    def _crudo_zip(f):
        with zipfile.ZipFile(f) as z:
            nombre = json.loads(z.read('backup_info.json'))['saveName']
            with zipfile.ZipFile(z.open('decrypted_bundle.zip')) as b:
                auto = nombre.endswith('sdmemory')
                dentro = next(n for n in b.namelist() if n.rsplit('/', 1)[-1] == ('memory.dat' if auto else nombre[-8:]))
                return b.read(dentro), AUTO if auto else nombre[-8:]

    def _leer_copia(self, cid):
        raiz = (self.datos / 'copias').resolve()
        ruta = (raiz / cid).resolve()
        if raiz not in ruta.parents or not ruta.exists():
            raise Fallo(T('Esa copia ya no está.'))
        if ruta.suffix == '.zip':
            crudo, slot = self._crudo_zip(ruta)
        else:
            i = json.loads((ruta / 'info.json').read_text('utf-8'))
            slot, crudo = i['slot'], (ruta / P.container_folder(i['slot']) / ('v%d' % i['version']) / '0').read_bytes()
        return _partida('copia', slot, X.decode(crudo, self._con_claves())[0], crudo)

    def abrir_archivo(self, ruta):
        """Una partida suelta: un contenedor de GTA VI (de Vodka o de PS5) o una copia .zip de este programa."""
        ruta = Path(ruta)
        try:
            crudo = self._crudo_zip(ruta)[0] if zipfile.is_zipfile(ruta) else ruta.read_bytes()
            p = _partida('archivo', X.parse_header(crudo).slot, X.decode(crudo, self._con_claves())[0], crudo, {'ruta': str(ruta)})
        except (OSError, KeyError, ValueError, StopIteration, X.XboxSaveError):
            raise Fallo(T('Ese archivo no es una partida de GTA VI que pueda leer.')) from None
        aid = uuid.uuid4().hex[:12]
        self._archivos[aid] = p
        return dict(self.ficha(p), slot=aid, archivo=ruta.name)

    # ---------------------------------------------------------------- otros .elf
    def elfs(self):
        """Los .elf más recientes de Descargas."""
        carpeta = Path(os.path.expandvars(r'%USERPROFILE%\Downloads'))
        try:
            lista = sorted((f for f in carpeta.glob('*.elf') if f.is_file()), key=lambda f: -f.stat().st_mtime)[:6]
        except OSError:
            lista = []
        return [self.elf(f) for f in lista]

    def elf(self, ruta):
        ruta = Path(ruta)
        eid = hashlib.sha256(os.path.normcase(str(ruta)).encode()).hexdigest()[:12]
        self._elfs[eid] = ruta
        e = ruta.stat()
        return {'id': eid, 'nombre': ruta.name, 'mb': round(e.st_size / 2**20, 1), 'fecha': fecha(e.st_mtime), 'carpeta': str(ruta.parent)}

    def enviar_elf(self, eid, paso=lambda t: None):
        ruta = self._elfs.get(eid)
        if not ruta or not ruta.is_file():
            raise Fallo(T('Ese archivo ya no está.'))
        datos = ruta.read_bytes()
        if datos[:4] != b'\x7fELF':
            raise Fallo(T('Ese archivo no es un .elf válido.'))
        with self.turno:
            paso(T('Enviando %s') % ruta.name)
            try:
                s = socket.create_connection((self.c['ps5_ip'], ELFLDR), 5)
            except OSError:
                raise Fallo(T('El cargador de la PS5 no responde. ¿Está hecho el jailbreak?')) from None
            salida, fin = b'', time.time() + 15
            with s:
                s.settimeout(3)
                try:
                    s.sendall(datos)
                    s.shutdown(socket.SHUT_WR)
                    paso(T('Esperando respuesta de la PS5'))
                    while time.time() < fin and len(salida) < 65536:
                        b = s.recv(4096)
                        if not b:
                            break
                        salida += b
                except socket.timeout:
                    pass
                except OSError as e:
                    raise Fallo(T('La PS5 cortó el envío: %s') % e) from None
        lineas = [l for l in salida.decode('utf-8', 'replace').splitlines() if l.strip()]
        self.anotar(T('Enviado %s (%s)') % (ruta.name, hashlib.sha256(datos).hexdigest()[:16]))
        return T('%s enviado.%s') % (ruta.name, '\n\n' + '\n'.join(lineas[-6:]) if lineas else T(' La PS5 no devolvió ningún mensaje; mira la tele.'))

    # ---------------------------------------------------------------- tareas y pantalla
    def lanzar(self, titulo, trabajo):
        if self.tarea['activa']:
            raise Fallo(T('Ya hay algo en marcha.'))
        t = self.tarea = {'n': self.tarea['n'] + 1, 'activa': True, 'titulo': titulo, 'pasos': [], 'ok': None, 'texto': ''}

        def paso(texto):
            t['pasos'].append(texto)
            self.anotar(texto)

        def hilo():
            try:
                t['texto'], t['ok'] = trabajo(paso), True
            except Exception as e:
                t['texto'], t['ok'] = explicar(e), False
                self.anotar('%s: %s' % (type(e).__name__, e))
            self.anotar(t['texto'])
            t['activa'] = False
        threading.Thread(target=hilo).start()

    def ficha(self, p):
        lado = p.lado if p.lado in ('pc', 'ps5') else ''
        return {'lado': p.lado, 'slot': p.slot, 'ranura': nombre_ranura(p.slot), 'titulo': p.titulo, 'porcentaje': round(p.porcentaje, 1), 'fecha': fecha(self.hora(p)),
                'hora': self.hora(p), 'huella': p.huella[:12], 'ruta': (p.extra or {}).get('ruta', ''), 'auto': p.slot == AUTO,
                'protegida': bool(lado) and self.protegida(lado, p.slot), 'ajena': bool(lado) and self._ajena(lado, p)}

    def estado(self):
        lugar = self.pc.get('lugar')
        # Libre es la que no tiene carpeta, no la que no se ha podido leer.
        ocupadas = {s for s in RANURAS if lugar and (Path(lugar['ruta']) / P.container_folder(s)).exists()}
        return {'ps5': dict(self.ps5, usuario=self.c['ps5_usuario']),
                'pc': {'fase': self.pc['fase'], 'juego': self.pc['juego'], 'error': self.pc['error'], 'lugar': lugar and lugar['id'], 'ruta': lugar and lugar['ruta'],
                       'lugares': self.lugares(), 'libres': [{'slot': s, 'ranura': nombre_ranura(s)} for s in RANURAS if s not in ocupadas] if lugar else []},
                'partidas': {l: [self.ficha(p) for p in v] for l, v in self.partidas.items()},
                'sugerencia': self.sugerencia(), 'tarea': self.tarea, 'ajustes': {'auto_modulo': self.c['auto_modulo'], 'claves': bool(self.claves), 'idioma': self.c['idioma']},
                'faltan': [{'id': k, 'nombre': T(z['nombre']), 'para': T(z['para']), 'kb': z['kb'], 'de': z['de']} for k, z in ((k, PIEZAS[k]) for k in self.faltan())]}

    def cerrar(self):
        self._fin.set()


def explicar(e):
    """Cualquier error, en palabras del usuario."""
    if isinstance(e, Fallo):
        return str(e)
    codigo = getattr(e, 'code', '')
    textos = {
        'jb_unreachable': T('La PS5 ha dejado de responder. Comprueba que siga encendida y con el jailbreak hecho.'),
        'jb_elfldr_unreachable': T('El cargador de la PS5 no responde. ¿Está hecho el jailbreak?'),
        'vodka_running': T('GTA VI está abierto en el PC. Ciérralo y vuelve a intentarlo.'),
        'xbox_keys_missing': T('Faltan las claves de guardado. Descárgalas desde Partidas.'),
    }
    return textos.get(codigo) or T('Algo ha fallado: %s') % (e or type(e).__name__)
