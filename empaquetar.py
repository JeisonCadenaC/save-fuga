# Save Fuga - Copyright (C) 2026 JeisonCadenaC. GPL v3 con los términos adicionales de NOTICE.
"""Crea dist/SaveFuga-<versión>-win64.zip: la app con su propio Python, para que no haya que instalar nada."""
import hashlib, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PY = Path(sys.base_prefix)
CSC = Path(os.environ['SystemRoot']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
version = re.search(r"^VERSION = '([\d.]+)'", (AQUI / 'programa/app.py').read_text('utf-8'), re.M).group(1)
destino = AQUI / 'dist' / 'Save Fuga'
if destino.exists():
    sys.exit('Ya existe %s: quítala antes de empaquetar.' % destino)

fuera = shutil.ignore_patterns('__pycache__', '*.pyc')
shutil.copytree(AQUI / 'programa', destino / 'programa', ignore=fuera)
for f in ('LICENSE', 'NOTICE', 'CREDITOS.md', 'LEEME.txt', 'README.txt'):
    shutil.copy(AQUI / f, destino / f)

p = destino / 'python'
p.mkdir()
for f in [*PY.glob('python*.dll'), *PY.glob('vcruntime*.dll'), PY / 'python.exe', PY / 'pythonw.exe', PY / 'LICENSE.txt']:
    shutil.copy(f, p / f.name)
shutil.copytree(PY / 'DLLs', p / 'DLLs', ignore=fuera)
shutil.copytree(PY / 'Lib', p / 'Lib', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'test', 'tests', 'idlelib', 'ensurepip', 'site-packages', 'turtledemo', 'pydoc_data', 'venv'))
shutil.copytree(PY / 'tcl', p / 'tcl', ignore=shutil.ignore_patterns('demos', '*.lib', '*.sh', 'tzdata', 'nmake'))
import cryptography
sitio = Path(cryptography.__file__).parents[1]
libs = p / 'Lib/site-packages'
libs.mkdir()
for f in sitio.iterdir():
    if re.match(r'(cryptography|_?cffi)', f.name):
        if f.is_dir():
            shutil.copytree(f, libs / f.name, ignore=fuera)
        else:
            shutil.copy(f, libs / f.name)

subprocess.run([str(CSC), '/nologo', '/codepage:65001', '/target:winexe', '/win32icon:programa\\icono.ico', '/r:System.Windows.Forms.dll',
                '/out:' + str(destino / 'Save Fuga.exe'), 'programa\\lanzador\\lanzador.cs'], cwd=AQUI, check=True)

salida = AQUI / 'dist' / ('SaveFuga-%s-win64.zip' % version)
with zipfile.ZipFile(salida, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in sorted(destino.rglob('*')):
        if f.is_file():
            z.write(f, f.relative_to(destino.parent))
print(salida.name, '%.1f MB' % (salida.stat().st_size / 2**20), hashlib.sha256(salida.read_bytes()).hexdigest())
