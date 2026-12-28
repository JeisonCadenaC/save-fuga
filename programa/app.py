# Save Fuga - Copyright (C) 2026 JeisonCadenaC (https://github.com/JeisonCadenaC/save-fuga)
# GPL v3 con los términos adicionales de NOTICE. Sin garantía.
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
"""El servidor local y la ventana."""
import ctypes, http.server, json, os, secrets, subprocess, sys, threading, time, traceback, webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import motor, textos
from motor import Fallo
from textos import T

DATOS = motor.AQUI.parent / 'datos'
VERSION = '1.1.0'
ENLACES = {'autor': 'https://github.com/JeisonCadenaC', 'proyecto': 'https://github.com/JeisonCadenaC/save-fuga',
           'savegarage': 'https://github.com/NotHGM/save-garage', 'modulo': 'https://github.com/chewlord76/save-garage-jb-ps5',
           'claves': 'https://github.com/alfizari/GTA-6-Save-decrypt'}
ABIERTO = 150           # segundos sin noticias de la ventana antes de cerrar; minimizada, Edge solo la deja hablar una vez por minuto


def dialogo(tipo, **k):
    """Un cuadro de Windows para elegir archivo o carpeta. Devuelve la ruta o ''."""
    import tkinter as tk
    from tkinter import filedialog
    r = []
    def abrir():
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes('-topmost', True)
        r.append((filedialog.askdirectory if tipo == 'carpeta' else filedialog.askopenfilename)(parent=raiz, **k))
        raiz.destroy()
    t = threading.Thread(target=abrir)
    t.start()
    t.join()
    return r[0] if r else ''


class Acciones:
    """Lo que puede pedir la pantalla. Cada método recibe el JSON enviado y devuelve otro."""

    def __init__(self, m):
        self.m = m

    def plan(self, d):
        return self.m.plan(d['origen'], d['destino'], bool(d.get('auto')))

    def ejecutar(self, d):
        self.m.lanzar(T('Pasando la partida'), lambda paso: self.m.ejecutar(d['id'], paso))

    def copias(self, d):
        return {'copias': self.m.copias()}

    def actualizar(self, d):
        self.m._cache.clear()
        self.m.mirar_pc()
        self.m.mirar_ps5()

    def consola(self, d):
        self.m.usar_consola(d['ip'])

    def olvidar(self, d):
        self.m.olvidar_consola()

    def buscar(self, d):
        ips = self.m.buscar_a_fondo()
        if not ips:
            raise Fallo(T('No encuentro ninguna PS5 con el jailbreak hecho en tu red.'))
        return {'ips': ips}

    def modulo(self, d):
        self.m.lanzar(T('Cargando el módulo en la PS5'), self._modulo)

    def _modulo(self, paso):
        paso(T('Enviando el módulo'))
        self.m.inyectar()
        if self.m.ps5['fase'] == 'error':
            raise Fallo(self.m.ps5['error'])
        return T('Módulo cargado. Ya puedo leer tus partidas.')

    def usuario(self, d):
        if d['uid'] in self.m.ps5['usuarios']:
            self.m.c['ps5_usuario'] = d['uid']
            self.m.guardar()
            self.m.mirar_ps5()

    def lugar(self, d):
        l = next((l for l in self.m.lugares() if l['id'] == d['id']), None)
        if l:
            self.m.c['pc_carpeta'] = l['ruta']
            self.m.guardar()
            self.m.mirar_pc()

    def carpeta(self, d):
        r = dialogo('carpeta', title=T('Carpeta con las partidas de Vodka'))
        if r:
            self.m.usar_carpeta(r)
            self.m.mirar_pc()

    def archivo(self, d):
        r = dialogo('archivo', title=T('Abrir una partida de GTA VI'))
        return {'partida': self.m.abrir_archivo(r) if r else None}

    def claves(self, d):
        r = dialogo('archivo', title=T('Archivo de claves'), filetypes=[(T('Claves'), '*.json *.py'), (T('Todos'), '*.*')])
        if r:
            self.m.poner_claves(r)
            self.m.mirar_pc()

    def descargar(self, d):
        self.m.lanzar(T('Descargando lo que falta'), self.m.descargar)

    def enlace(self, d):
        webbrowser.open(ENLACES[d['a']])

    def proteger(self, d):
        self.m.proteger('pc' if d['lado'] == 'pc' else 'ps5', d['slot'], bool(d['si']))

    def ajustes(self, d):
        if 'auto_modulo' in d:
            self.m.c['auto_modulo'] = bool(d['auto_modulo'])
        if d.get('idioma') in ('', *textos.IDIOMAS):
            self.m.c['idioma'] = d['idioma']
            textos.usar(d['idioma'])
        self.m.guardar()

    def elfs(self, d):
        return {'elfs': self.m.elfs()}

    def elegir_elf(self, d):
        r = dialogo('archivo', title=T('Elegir un .elf para la PS5'), initialdir=os.path.expandvars(r'%USERPROFILE%\Downloads'), filetypes=[(T('Programas de PS5'), '*.elf *.bin')])
        return {'elf': self.m.elf(r) if r else None}

    def enviar_elf(self, d):
        self.m.lanzar(T('Enviando a la PS5'), lambda paso: self.m.enviar_elf(d['id'], paso))

    def abrir(self, d):
        l = self.m.pc.get('lugar')
        ruta = DATOS / 'copias' if d['que'] == 'copias' else Path(l['ruta']) if l else None
        if ruta:
            ruta.mkdir(parents=True, exist_ok=True)
            os.startfile(ruta)


def servidor(m, llave):
    acciones = Acciones(m)
    visto = [time.time()]

    class Manejador(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a):
            pass

        def responder(self, codigo, cuerpo, tipo='application/json; charset=utf-8'):
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(cuerpo)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(cuerpo)

        def json(self, d, codigo=200):
            self.responder(codigo, json.dumps(d, ensure_ascii=False).encode())

        def permitido(self, dada):
            # Solo esta ventana: ni otra página del navegador ni otro equipo de la red.
            return self.headers.get('Host') == '127.0.0.1:%d' % self.server.server_port and secrets.compare_digest(dada or '', llave)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == '/icono.ico':
                return self.responder(200, (motor.AQUI / 'icono.ico').read_bytes(), 'image/x-icon')
            if u.path == '/':
                if not self.permitido(parse_qs(u.query).get('k', [''])[0]):
                    return self.responder(403, b'')
                return self.responder(200, (motor.AQUI / 'web/index.html').read_bytes(), 'text/html; charset=utf-8')
            if u.path == '/api/textos' and self.permitido(self.headers.get('X-Llave')):
                return self.json({'idioma': textos.idioma, 'textos': textos.EN if textos.idioma == 'en' else {}})
            if u.path == '/api/estado' and self.permitido(self.headers.get('X-Llave')):
                visto[0] = time.time()
                return self.json(dict(m.estado(), version=VERSION))
            self.responder(404, b'')

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            cuerpo = self.rfile.read(min(n, 65536))
            nombre = self.path.removeprefix('/api/')
            if nombre == 'adios' and self.permitido(self.headers.get('X-Llave')):
                visto[0] = time.time() - ABIERTO + 8        # si era una recarga, enseguida vuelve a preguntar
                return self.json({})
            if not self.permitido(self.headers.get('X-Llave')) or nombre.startswith('_') or not callable(getattr(acciones, nombre, None)):
                return self.responder(404, b'')
            try:
                self.json(getattr(acciones, nombre)(json.loads(cuerpo or b'{}')) or {})
            except Exception as e:
                if not isinstance(e, Fallo):
                    m.anotar(traceback.format_exc())
                self.json({'error': motor.explicar(e)}, 400)

    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Manejador)
    s.daemon_threads = True
    s.visto = visto
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def abrir_ventana(url):
    for base in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'):
        exe = Path(os.environ.get(base, '')) / 'Microsoft/Edge/Application/msedge.exe'
        if exe.is_file():
            # Un perfil propio: ventana aparte, sin tus pestañas ni extensiones.
            return subprocess.Popen([str(exe), '--app=' + url, '--user-data-dir=' + str(DATOS / 'ventana'), '--window-size=1120,800', '--no-first-run',
                                     '--no-default-browser-check', '--disable-sync', '--disable-extensions', '--disable-features=msEdgeSidebarV2,Translate'])
    webbrowser.open(url)
    return None


def principal():
    DATOS.mkdir(parents=True, exist_ok=True)
    sesion = DATOS / 'sesion.json'
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, 'SaveFugaGTAVI')
    if ctypes.windll.kernel32.GetLastError() == 183:
        # Ya está en marcha: otra ventana sobre el mismo programa.
        try:
            abrir_ventana(json.loads(sesion.read_text('utf-8'))['url'])
        except (OSError, ValueError, KeyError):
            ctypes.windll.user32.MessageBoxW(None, T('Save Fuga ya está abierto.'), 'Save Fuga', 0x40)
        return
    m = motor.Motor(DATOS)
    llave = secrets.token_urlsafe(24)
    s = servidor(m, llave)
    url = 'http://127.0.0.1:%d/?k=%s' % (s.server_port, llave)
    sesion.write_text(json.dumps({'url': url}), 'utf-8')
    abrir_ventana(url)
    s.visto[0] = time.time() + 20
    while time.time() - s.visto[0] < ABIERTO or m.tarea['activa']:
        time.sleep(1)
    m.cerrar()
    sesion.unlink(missing_ok=True)
    del mutex


if __name__ == '__main__':
    textos.usar('')
    try:
        principal()
    except Exception:
        texto = traceback.format_exc()
        try:
            (DATOS / 'error.txt').write_text(texto, 'utf-8')
        except OSError:
            pass
        ctypes.windll.user32.MessageBoxW(None, T('No se ha podido abrir.\n\n') + texto[-900:], 'Save Fuga', 0x10)
        sys.exit(1)
