"""entorno.py — que cada script encuentre lo que instaló el Paso 0, lo haya instalado donde lo haya instalado.

El Paso 0 instala Playwright y Pillow en un entorno propio de la skill (~/.dakexplica/entorno-revision-movil),
porque muchos Python ya no dejan instalar paquetes "sueltos" (Homebrew en Mac, Linux nuevos: el error
"externally-managed-environment"). Así funciona igual con cualquier python3 que tenga la persona.

Cada script llama a preparar() antes de importar nada más:
  1. agrega la carpeta de paquetes del usuario (lo que se instaló con pip --user en versiones viejas),
  2. si aun así falta algo y existe el entorno de la skill, vuelve a abrir el MISMO script con ese Python.
Sin dependencias: solo librería estándar.
"""
import importlib.util
import os
import site
import subprocess
import sys

# En Windows, cuando Claude corre el script, la salida va en cp1252: un ✓ o una ñ tumbaba el script.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ENTORNO = os.path.join(os.path.expanduser("~"), ".dakexplica", "entorno-revision-movil")
_MARCA = "DAK_REVISION_MOVIL_ENTORNO"


def python_del_entorno():
    if os.name == "nt":
        return os.path.join(ENTORNO, "Scripts", "python.exe")
    return os.path.join(ENTORNO, "bin", "python")


def en_el_entorno():
    try:
        return os.path.realpath(sys.prefix) == os.path.realpath(ENTORNO)
    except OSError:
        return False


def faltan(modulos):
    return [m for m in modulos if importlib.util.find_spec(m) is None]


def preparar(necesita=("playwright", "PIL")):
    try:
        usuario = site.getusersitepackages()
        if usuario not in sys.path:
            sys.path.append(usuario)
    except Exception:
        pass
    if not faltan(necesita) or en_el_entorno() or os.environ.get(_MARCA):
        return
    py = python_del_entorno()
    if not os.path.exists(py):
        return                      # el script dará su mensaje de "corre el Paso 0"
    env = dict(os.environ, **{_MARCA: "1"})
    argv = [py, os.path.abspath(sys.argv[0])] + sys.argv[1:]
    sys.stdout.flush(); sys.stderr.flush()
    if os.name == "nt":             # en Windows execv no reemplaza bien el proceso: se abre y se espera
        os._exit(subprocess.run(argv, env=env).returncode)
    os.execve(py, argv, env)


FALTA_PASO0 = ("Falta {que}. Es gratis y lo instala el Paso 0 de la skill (pide permiso antes):\n"
               "  python3 {paso0}\n  python3 {paso0} --instalar")


def mensaje_falta(que):
    return FALTA_PASO0.format(que=que, paso0=os.path.join(os.path.dirname(os.path.abspath(__file__)), "paso0.py"))
