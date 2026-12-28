# Una PS5 simulada y una copia de las partidas del PC, para probar sin tocar nada real.
import json, os, shutil, sys, time, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.stdout.reconfigure(encoding='utf-8')
import motor
from motor import J, P, V, X


class PS5:
    def __init__(self, copias):
        self.encendida, self.reposo, self.jailbreak, self.modulo, self.juego, self.juego_pc = True, False, True, True, False, False
        self.ip, self.romper, self.inyecciones, self.partidas = '10.0.0.5', False, 0, {}
        for z in sorted(Path(copias).rglob('*.zip')):
            a = zipfile.ZipFile(z)
            i = json.loads(a.read('backup_info.json')); n = i['saveName']
            if 'SARC' in n or 'sdmemory' in n:
                self.partidas[n] = dict(uid=i['uid'], titleId=i['titleId'], saveName=n, path='/x/' + n, size=i['rawSize'], mtime=1,
                                        isStory='SARC' in n, isAutosave='sdmemory' in n, paquete=a.read('decrypted_bundle.zip'))

    def _viva(self):
        if not (self.encendida and not self.reposo and self.modulo):
            raise J.JbPs5Error('jb_unreachable', 'simulada')

    def conectar(self):
        def descubrir(ips=(), espera=0):
            if not self.encendida or (ips and self.ip not in ips):
                return {}
            return {self.ip: {'ip': self.ip, 'nombre': 'PS5-PRUEBA', 'tipo': 'PS5', 'encendida': not self.reposo, 'version': '14.42', 'id': 'abc'}}

        def health(ip, puerto):
            self._viva()
            return {'ok': True, 'foregroundUser': next(iter(self.partidas.values()))['uid']}

        def desplegar(ip, elf):
            time.sleep(0.3)
            if not self.jailbreak:
                raise J.JbPs5Error('jb_elfldr_unreachable')
            assert Path(elf).read_bytes()[:4] == b'\x7fELF'
            self.modulo, self.inyecciones = True, self.inyecciones + 1

        def lista(ip, puerto):
            self._viva()
            return [{k: v for k, v in s.items() if k != 'paquete'} for s in self.partidas.values()]

        def empujar(ip, puerto, ruta, z, confirm_overwrite):
            self._viva()
            assert confirm_overwrite is True and not self.juego
            if not self.romper:
                self.por(ruta)['paquete'] = z        # la de verdad tampoco cambia la hora del archivo

        motor.descubrir = descubrir
        motor.puerto_abierto = lambda ip, p, e=1: self.encendida and self.jailbreak and p in (motor.ELFLDR, motor.PAYLOADS)
        J.health, J.auto_deploy, J.list_saves, J.push_bundle = health, desplegar, lista, empujar
        J.pull_bundle = lambda ip, p, r: self.por(r)['paquete']
        J.download_raw = lambda ip, p, r: b'imagen'
        motor.Motor.juego_ps5 = lambda m: self.juego
        V.running = lambda: self.juego_pc
        V.candidates = lambda: []

    def por(self, ruta):
        return self.partidas[ruta.rsplit('/', 1)[-1]]


def montar(tmp, copias, **k):
    tmp = Path(tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    real = V.data_root(os.path.expandvars(r'%APPDATA%\app.skuza.vodka'))
    prov, = V.providers(real)
    shutil.copytree(prov, tmp / 'vodka' / prov.relative_to(real))
    (tmp / 'datos').mkdir()
    (tmp / 'datos/config.json').write_text(json.dumps({'pc_otras': [str(tmp / 'vodka')], 'protegidas': ['pc:SARC0001', 'pc:SARC0003'], 'parejas': {'SARC0002': 'SARC0003'}, 'idioma': 'es'}))
    ps5 = PS5(copias)
    ps5.conectar()
    return motor.Motor(tmp / 'datos', **k), ps5, tmp
