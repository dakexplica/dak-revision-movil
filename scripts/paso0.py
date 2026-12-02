#!/usr/bin/env python3
"""Paso 0 de dak-revision-movil: revisa que esté todo lo que la skill necesita.

  python3 paso0.py              → solo revisa y explica qué falta (no instala nada)
  python3 paso0.py --instalar   → instala lo que falta (solo con permiso de la persona)
  python3 paso0.py --con-ventana → baja el navegador con ventana (solo para páginas con login: sesion.py)

Necesita: Python 3.9+, Playwright (para abrir la página como cada dispositivo), su navegador
Chromium y Pillow (para las capturas). ffmpeg solo hace falta para revisar videos. Xcode solo
para la prueba opcional en Safari real (Mac). Todo es gratis.

Dónde instala: en un espacio propio de la skill (~/.dakexplica/entorno-revision-movil), sin tocar
el Python de la persona. Así funciona también con Python de Homebrew o de Linux, que no dejan
instalar paquetes sueltos ("externally-managed-environment"). Para quitarlo: borrar esa carpeta.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402
entorno.preparar(("playwright", "PIL"))
import atexit  # noqa: E402
import importlib.util  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402


def _aviso_version():
    """Al terminar, revisa en silencio si hay versión nueva de la skill (máx. 1 vez al día)."""
    try:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "version.py")
        spec = importlib.util.spec_from_file_location("dak_version", ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        modulo.avisar()
    except Exception:
        pass


atexit.register(_aviso_version)

instalar = '--instalar' in sys.argv
if '--con-ventana' in sys.argv:
    # Solo para páginas con login (sesion.py abre una ventana para que la persona entre). ~170 MB, gratis.
    print('Bajando el navegador con ventana (para entrar tú a una página con login; unos 170 MB, gratis)…', flush=True)
    sys.exit(subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium']).returncode)
PY = 'python' if os.name == 'nt' else 'python3'
faltan = []


def ok(t): print(f'  ✓ {t}')
def no(t, por): print(f'  ✗ {t} — {por}'); faltan.append(t)


print('Revisando lo que necesita la skill dak-revision-movil:\n')
v = sys.version_info
if v >= (3, 9):
    ok(f'Python {v.major}.{v.minor}')
else:
    no('Python 3.9 o más nuevo', f'tienes {v.major}.{v.minor}; bájalo gratis de python.org')
    print('\nCon un Python tan viejo no se puede seguir. Instala uno nuevo y vuelve a correr el Paso 0.')
    sys.exit(1)

tiene_pw = importlib.util.find_spec('playwright') is not None
ok('Playwright') if tiene_pw else no('Playwright', 'abre tu página como si fuera cada celular, tableta o compu')
ok('Pillow') if importlib.util.find_spec('PIL') else no('Pillow', 'arma las capturas y las marca en rojo')

chromium = False
if tiene_pw:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
            chromium = True
    except Exception:
        pass
ok('Navegador Chromium de Playwright') if chromium else no('Navegador Chromium de Playwright', 'es el navegador con el que revisa (se baja una vez)')

if shutil.which('ffmpeg'):
    ok('ffmpeg (para videos)')
else:
    print('  · ffmpeg no está: solo hace falta si quieres revisar videos (macOS: brew install ffmpeg · '
          'Windows: winget install ffmpeg · Linux: sudo apt install ffmpeg)')
if sys.platform == 'darwin':
    # xcode-select -p no abre ninguna ventana; xcrun sí podría pedir instalar herramientas si no están
    hay_xcode = subprocess.run(['xcode-select', '-p'], capture_output=True).returncode == 0 and \
        shutil.which('xcrun') and subprocess.run(['xcrun', 'simctl', 'help'], capture_output=True).returncode == 0
    print('  ✓ Xcode (Safari real, opcional)' if hay_xcode
          else '  · Xcode no está: es opcional, solo para probar en el Safari real de iPhone/iPad')

if not faltan:
    print('\nTodo listo. Ya puedes revisar tu página.')
    sys.exit(0)
if not instalar:
    print('\nFalta: ' + ', '.join(faltan) + '.')
    print('Todo es gratis. Se bajan unos 150 MB (1 a 3 minutos, una sola vez) y se instala en un espacio'
          '\npropio de la skill: no toca tu Python ni tus otros programas.')
    print(f'Para instalarlo (con tu permiso): {PY} paso0.py --instalar')
    sys.exit(1)

paquetes = 'Playwright' in faltan or 'Pillow' in faltan
print('\nInstalando lo que falta (gratis; 1 a 3 minutos la primera vez)…', flush=True)
py = sys.executable
if paquetes and not entorno.en_el_entorno():
    py = entorno.python_del_entorno()
    if not os.path.exists(py):
        print('  · Creando un espacio propio para la skill (no toca tu Python)…', flush=True)
        subprocess.run([sys.executable, '-m', 'venv', entorno.ENTORNO])
    if not os.path.exists(py):
        # Sin venv (algunos Linux no lo traen): último recurso, pip --user
        print('  · No se pudo crear el espacio propio; pruebo instalar en tu usuario…', flush=True)
        py = sys.executable
        r = subprocess.run([py, '-m', 'pip', 'install', '--user', 'playwright', 'pillow'])
        if r.returncode:
            print('\nNo se pudo instalar. En Linux suele faltar el módulo venv: sudo apt install python3-venv'
                  f'\n(y luego vuelve a correr {PY} paso0.py --instalar).')
            sys.exit(1)
        paquetes = False
if paquetes:
    # En el espacio propio van siempre los dos: así todos los scripts encuentran todo en un solo lugar
    print('  · Bajando Playwright y Pillow…', flush=True)
    r = subprocess.run([py, '-m', 'pip', 'install', '--disable-pip-version-check', '-q', 'playwright', 'pillow'])
    if r.returncode:
        print('\nNo se pudo bajar Playwright/Pillow. ¿Hay internet? Vuelve a intentarlo en un momento.')
        sys.exit(1)
print('  · Bajando el navegador (unos 100 MB)…', flush=True)
r = subprocess.run([py, '-m', 'playwright', 'install', 'chromium', '--only-shell'])
if r.returncode:   # Playwright viejo sin --only-shell
    r = subprocess.run([py, '-m', 'playwright', 'install', 'chromium'])
if r.returncode:
    print(f'\nNo se pudo bajar el navegador. Vuelve a intentarlo: {PY} paso0.py --instalar')
    sys.exit(1)
print('\nListo. Confirmo que quedó todo:\n', flush=True)
r = subprocess.run([py, os.path.abspath(__file__)], env=dict(os.environ, DAK_REVISION_MOVIL_ENTORNO='1'))
sys.exit(r.returncode)
