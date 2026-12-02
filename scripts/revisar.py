#!/usr/bin/env python3
"""revisar.py — mide una página web en muchos dispositivos a la vez.

Abre la página como la abriría un iPhone, un Android, un plegable, un iPad, una
tableta Android y varias compus (Mac y Windows), y en cada uno:
  1. baja hasta el final (para que carguen las fotos "lazy") y vuelve arriba,
  2. toma captura de lo que se ve al abrir (pantalla.png) y de la página entera (completa.png),
  3. corre auditoria.js (desbordes, textos cortados, botones chicos, letra chica,
     campos que hacen zoom en iPhone, barras fijas que tapan, 100vh, hover, fotos, video, 3D…),
  4. apunta errores de consola, archivos que no cargan y el peso de la página,
  5. marca en rojo sobre la captura completa dónde está cada error (marcado.png).
Al final arma hoja.png (todas las pantallas lado a lado) e informe.md en español.

Uso:
  python3 revisar.py <url | archivo.html | carpeta> [opciones]

  --dispositivos completo|rapido|telefonos|tabletas|compus|mac|moviles|iphone,android,...
                         (por defecto: completo = 15 dispositivos)
  --salida DIR           carpeta donde guardar todo (por defecto: ./revision-movil/<fecha>)
  --ruta /productos      página dentro del sitio (se puede repetir: --ruta / --ruta /tienda)
  --esperar 1500         milisegundos extra tras cargar (animaciones de entrada, 3D)
  --red-lenta            simula 4G lento en los teléfonos (mide si carga a tiempo)
  --motor auto|chromium|webkit   auto = webkit (motor de Safari) para iPhone/iPad si está instalado
  --sin-scroll           no bajar la página antes de capturar (páginas con scroll secuestrado)
  --alto-max 14000       corta la captura completa a este alto (px CSS)
  --estado sesion.json   entrar con la sesión guardada por sesion.py (login, tienda privada, preview)
  --cookies rechazar     pulsar "Rechazar" en el banner de cookies antes de medir (míralo primero CON banner)
  --esperar-a "<js>"     esperar a que esa expresión sea verdadera (3D o CDN lentos), además de --esperar

Siempre termina con código 0: un "error" aquí es un hallazgo, no una falla del script.
"""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import entorno  # noqa: E402  (encuentra lo que instaló el Paso 0, esté donde esté)
if __name__ == "__main__":
    entorno.preparar(("playwright", "PIL"))
import argparse
import datetime as dt
import functools
import http.server
import json
import os
import queue
import re
import socket
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urljoin, quote

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from dispositivos import DISPOSITIVOS, resolver, contexto_playwright, args_navegador  # noqa: E402

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
except ImportError:          # comparar.py usa este archivo sin necesitar Playwright
    sync_playwright = None
    class PWTimeout(Exception):
        pass

AUDITORIA_JS = (AQUI / "auditoria.js").read_text(encoding="utf-8")

# Botones de "rechazar" de los banners de cookies más comunes (Shopify, OneTrust, Cookiebot, CookieYes,
# Complianz, Iubenda) + textos genéricos. Siempre la opción más privada.
RECHAZAR_COOKIES_JS = """() => {
  const sels = ['#shopify-pc__banner__btn-decline', '#onetrust-reject-all-handler', '#CybotCookiebotDialogBodyButtonDecline',
    '.cky-btn-reject', '.cmplz-deny', '.iubenda-cs-reject-btn', '[data-cookie-reject]', '[data-action="reject"]'];
  for (const s of sels) { const b = document.querySelector(s); if (b && b.offsetParent !== null) { b.click(); return s; } }
  const textos = /^(rechazar( todas?| todo| cookies)?|denegar|no aceptar|solo (las )?necesarias|reject( all)?|decline( all)?|only necessary)$/i;
  for (const b of document.querySelectorAll('button, a, [role="button"]')) {
    if (b.offsetParent !== null && textos.test((b.innerText || '').trim())) { b.click(); return (b.innerText || '').trim(); }
  }
  return null;
}"""


def esperar_listo(page, args, consola):
    """--esperar-a: espera a que una expresión JS sea verdadera (más fiable que un tiempo fijo con 3D/CDN lentos)."""
    if not getattr(args, "esperar_a", None):
        return
    try:
        page.wait_for_function(args.esperar_a, timeout=args.timeout * 1000)
    except Exception:
        consola.append(f"--esperar-a no se cumplió en {args.timeout}s: {args.esperar_a}")


def manejar_cookies(page, args):
    if getattr(args, "cookies", "dejar") != "rechazar":
        return None
    try:
        r = page.evaluate(RECHAZAR_COOKIES_JS)
        if r:
            page.wait_for_timeout(600)
        return r
    except Exception:
        return None

SCROLL_JS = """async () => {
  const paso = Math.max(300, Math.floor(window.innerHeight * 0.8));
  let y = 0, vueltas = 0;
  while (vueltas < 40) {
    y += paso; window.scrollTo(0, y); vueltas++;
    await new Promise(r => setTimeout(r, 140));
    if (y >= document.documentElement.scrollHeight - window.innerHeight) break;
  }
  await new Promise(r => setTimeout(r, 300));
  window.scrollTo(0, 0);
  await new Promise(r => setTimeout(r, 450));
}"""

PESO_JS = """() => {
  const rs = performance.getEntriesByType('resource');
  const nav = performance.getEntriesByType('navigation')[0];
  let bytes = (nav && nav.transferSize) || 0;
  const porTipo = {};
  for (const r of rs) {
    const b = r.transferSize || r.encodedBodySize || 0;
    bytes += b;
    const t = r.initiatorType || 'otro';
    porTipo[t] = (porTipo[t] || 0) + b;
  }
  return { bytes, peticiones: rs.length + 1, porTipo,
           cargaMs: nav ? Math.round(nav.loadEventEnd - nav.startTime) : null };
}"""


# ---------------------------------------------------------------- servidor local
class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def _puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def servir(carpeta: Path) -> str:
    """Sirve una carpeta local por http (file:// rompe módulos JS, fetch y fuentes)."""
    puerto = _puerto_libre()
    handler = functools.partial(_Silencioso, directory=str(carpeta))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", puerto), handler)
    srv.handle_error = lambda *a: None  # el navegador corta descargas de video a medias: no es un error
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{puerto}/"


def resolver_objetivo(objetivo: str):
    if re.match(r"^https?://", objetivo):
        return objetivo, None
    p = Path(objetivo).expanduser().resolve()
    if p.is_dir():
        return servir(p), p
    if p.is_file():
        base = servir(p.parent)
        return base + quote(p.name), p.parent
    raise SystemExit(f"No encuentro '{objetivo}' (ni URL, ni archivo, ni carpeta).")


# ---------------------------------------------------------------- utilidades
def slug(t: str) -> str:
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t or "inicio"


def kb(n):
    if n is None:
        return "?"
    return f"{n/1024/1024:.1f} MB" if n > 1024 * 1024 else f"{n/1024:.0f} KB"


def webkit_disponible(pw):
    try:
        b = pw.webkit.launch()
        b.close()
        return True
    except Exception:
        return False


FUENTES = {
    True: ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
           "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
           "/System/Library/Fonts/Helvetica.ttc"],
    False: ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc"],
}


@functools.lru_cache(maxsize=64)
def fuente(tam, negrita=True):
    """Letra para las imágenes, en Mac, Windows y Linux (antes en Windows salía diminuta)."""
    from PIL import ImageFont
    for f in FUENTES[negrita] + FUENTES[not negrita]:
        try:
            return ImageFont.truetype(f, tam)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:
        return ImageFont.load_default()


COMPLETA_PREP_JS = """() => {
  const fijos = [...document.querySelectorAll('body *')].filter(e => {
    const p = getComputedStyle(e).position; return p === 'fixed' || p === 'sticky'; });
  fijos.forEach(e => e.setAttribute('data-rm-fijo', e.style.visibility || '__'));
  return { alto: document.documentElement.scrollHeight, vista: window.innerHeight, ancho: window.innerWidth };
}"""
COMPLETA_FIJOS_JS = """(ocultar) => document.querySelectorAll('[data-rm-fijo]').forEach(e => {
  if (ocultar) e.style.visibility = 'hidden';
  else { const v = e.getAttribute('data-rm-fijo'); e.style.visibility = v === '__' ? '' : v; e.removeAttribute('data-rm-fijo'); }
})"""


def captura_completa(page, destino: Path, alto_max: int, sin_scroll=False):
    """Página entera pegando capturas de pantalla una debajo de otra.
    NO se usa full_page de Playwright: en modo celular de Chromium, full_page apaga la emulación táctil
    (después de la captura (hover: hover) pasa a ser true) y la imagen enseña estilos de compu.
    Las barras fijas solo aparecen en el primer tramo (si no, se repetirían en cada pantalla)."""
    from PIL import Image
    import io
    if sin_scroll:
        page.screenshot(path=str(destino), scale="css", timeout=30000)
        return
    info = page.evaluate(COMPLETA_PREP_JS)
    alto = min(int(info["alto"]), alto_max)
    vista = max(1, int(info["vista"]))
    lienzo = None
    y, n = 0, 0
    try:
        while y < alto and n < 60:
            page.evaluate(f"() => window.scrollTo(0, {y})")
            page.wait_for_timeout(160)
            real = int(page.evaluate("() => Math.round(window.scrollY)"))
            img = Image.open(io.BytesIO(page.screenshot(scale="css", timeout=30000))).convert("RGB")
            if lienzo is None:
                lienzo = Image.new("RGB", (img.width, alto), (255, 255, 255))
            lienzo.paste(img, (0, real))
            if n == 0:
                page.evaluate(COMPLETA_FIJOS_JS, True)
            n += 1
            if real + vista >= alto:
                break
            y = real + vista
    finally:
        page.evaluate(COMPLETA_FIJOS_JS, False)
        page.evaluate("() => window.scrollTo(0, 0)")
    if lienzo is not None:
        lienzo.save(destino)


# ---------------------------------------------------------------- una revisión
def revisar_dispositivo(pw, navegadores, clave, url, carpeta: Path, args):
    nombre, w, h, dpr, plat, tipo, _ = DISPOSITIVOS[clave]
    motor = "chromium"
    if plat == "ios" and args.motor in ("auto", "webkit") and navegadores.get("webkit"):
        motor = "webkit"
    if args.motor == "chromium":
        motor = "chromium"
    nav = navegadores[motor]
    ctx_opts = contexto_playwright(clave)
    if motor == "webkit":
        ctx_opts.pop("is_mobile", None) if tipo == "compu" else None
    if args.estado:
        ctx_opts["storage_state"] = args.estado
    ctx = nav.new_context(**ctx_opts)
    page = ctx.new_page()
    consola, fallidas = [], []
    from urllib.parse import urlparse
    host_pagina = urlparse(url).hostname or ""
    def _consola(m):
        if m.type != "error":
            return
        origen = urlparse((m.location or {}).get("url") or "").hostname or host_pagina
        tercero = origen and host_pagina and not (origen == host_pagina or origen.endswith("." + ".".join(host_pagina.split(".")[-2:])))
        consola.append(("[terceros: " + origen + "] " if tercero else "") + m.text[:300])
    page.on("console", _consola)
    page.on("pageerror", lambda e: consola.append(f"JS: {str(e)[:300]}"))
    criticas = []
    from urllib.parse import urlparse as _up
    _host = _up(url).hostname or ""
    _base = ".".join(_host.split(".")[-2:])
    CDN_PROPIOS = ("cdn.shopify.com", "cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com", "esm.sh", "ga.jspm.io")
    def _fallo(r):
        fallidas.append(f"{r.failure or 'falló'} {r.url[:160]}")
        h = _up(r.url).hostname or ""
        propio = h == _host or (_base and h.endswith("." + _base)) or h in ("127.0.0.1", "localhost") or h in CDN_PROPIOS
        # Esencial = el documento principal, o un script/CSS de la propia página o de su CDN.
        # Iframes de terceros (Shop Pay, Google, Facebook…) que el navegador bloquea NO son esenciales.
        es_doc_principal = r.resource_type == "document" and r.frame == page.main_frame
        if es_doc_principal or (r.resource_type in ("script", "stylesheet") and propio):
            criticas.append(f"{r.resource_type}: {r.url[:160]} ({r.failure or 'falló'})")
    page.on("requestfailed", _fallo)
    page.on("response", lambda r: fallidas.append(f"{r.status} {r.url[:160]}") if r.status >= 400 else None)

    if args.red_lenta and tipo == "telefono" and motor == "chromium":
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        # "4G lento": ~1.6 Mbps bajada, 150 ms de latencia
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150,
                 "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8})

    t0 = time.time()
    try:
        page.goto(url, wait_until="load", timeout=args.timeout * 1000)
    except PWTimeout:
        consola.append(f"La página no terminó de cargar en {args.timeout}s")
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except PWTimeout:
        pass
    esperar_listo(page, args, consola)
    carga_s = round(time.time() - t0, 1)
    page.wait_for_timeout(args.esperar)
    manejar_cookies(page, args)
    if not args.sin_scroll:
        try:
            page.evaluate(SCROLL_JS)
        except Exception as e:
            consola.append(f"No se pudo recorrer la página: {e}")

    carpeta.mkdir(parents=True, exist_ok=True)
    try:
        page.screenshot(path=str(carpeta / "pantalla.png"), scale="css", animations="disabled", timeout=30000)
    except Exception as e:
        consola.append(f"Captura de pantalla falló: {e}")

    try:
        datos = page.evaluate(AUDITORIA_JS, {"plataforma": plat, "ancho": w, "alto": h})
    except Exception as e:
        datos = {"hallazgos": [], "inventario": {}, "error": str(e), "ancho": w, "alto": h, "altoPagina": h}

    try:
        captura_completa(page, carpeta / "completa.png", args.alto_max, args.sin_scroll)
    except Exception as e:
        consola.append(f"Captura completa falló: {e}")

    try:
        peso = page.evaluate(PESO_JS)
    except Exception:
        peso = {}
    ctx.close()

    vacia = pantalla_vacia(carpeta / "pantalla.png")
    if criticas:
        datos.setdefault("hallazgos", []).insert(0, {"id": "carga-fallida", "gravedad": "error",
            "titulo": "No cargó un archivo esencial (script/estilos)",
            "detalle": "; ".join(criticas[:3]) + ". Lo demás de esta revisión NO es confiable en este dispositivo: vuelve a correrlo."})
    if vacia:
        datos.setdefault("hallazgos", []).insert(0, {"id": "pantalla-vacia", "gravedad": "error",
            "titulo": "La pantalla salió vacía (toda de un color)",
            "detalle": "Puede ser que la página no cargó (red, error de JS) o que tarda más: prueba con --esperar más alto. Si en los demás dispositivos sí se ve, es un problema SOLO de este tamaño."})
    datos.update({
        "carga_fallida": bool(criticas or vacia),
        "clave": clave, "nombre": nombre, "plataforma": plat, "tipo": tipo, "motor": motor,
        "consola": list(dict.fromkeys(consola))[:15],
        "fallidas": list(dict.fromkeys(f for f in fallidas if "favicon" not in f))[:15],
        "peso": peso, "carga_s": carga_s, "url": url,
    })
    (carpeta / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    marcar(carpeta, datos)
    return datos


def pantalla_vacia(f: Path):
    """True si la captura es prácticamente de un solo color (página que no cargó)."""
    try:
        from PIL import Image, ImageStat
        im = Image.open(f).convert("L").resize((80, 160))
        return ImageStat.Stat(im).stddev[0] < 3
    except Exception:
        return False


def marcar(carpeta: Path, datos):
    """Dibuja recuadros numerados sobre completa.png donde hay errores/avisos."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    f = carpeta / "completa.png"
    if not f.exists():
        return
    img = Image.open(f).convert("RGB")
    d = ImageDraw.Draw(img)
    ft = fuente(14)
    n = 0
    for hz in datos.get("hallazgos", []):
        rc = hz.get("rect")
        if not rc or hz["gravedad"] == "info":
            continue
        n += 1
        hz["marca"] = n
        color = (230, 30, 30) if hz["gravedad"] == "error" else (240, 150, 0)
        x0, y0 = max(0, rc["x"]), max(0, rc["y"])
        x1, y1 = min(img.width - 1, rc["x"] + rc["w"]), min(img.height - 1, rc["y"] + rc["h"])
        if x1 <= x0 or y1 <= y0:
            continue
        d.rectangle([x0, y0, x1, y1], outline=color, width=3)
        d.rectangle([x0, max(0, y0 - 18), x0 + 26, max(18, y0)], fill=color)
        d.text((x0 + 4, max(0, y0 - 17)), str(n), fill="white", font=ft)
    if n:
        img.save(carpeta / "marcado.png")
        (carpeta / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


CORTO = {"iphone-se": "iPhone SE", "iphone": "iPhone", "iphone-max": "iPhone Pro Max", "android-chico": "Android chico",
         "android": "Android grande", "plegable": "plegable", "iphone-acostado": "iPhone acostado",
         "ipad-mini": "iPad mini", "ipad": "iPad", "ipad-acostado": "iPad horizontal", "tablet-android": "Galaxy Tab",
         "laptop-chica": "laptop 1366", "macbook-air": "MacBook Air", "macbook-pro": "MacBook Pro", "monitor": "monitor grande"}
GRUPO_TXT = {"telefono": ("celular", "celulares"), "tableta": ("tableta", "tabletas"), "compu": ("compu", "compus")}
VERDE, ROJO, TINTA, GRIS, PAPEL = (22, 163, 74), (226, 61, 46), (11, 13, 18), (107, 114, 128), (244, 245, 247)


def n_errores(d):
    return sum(1 for x in d.get("hallazgos", []) if x["gravedad"] == "error")


def donde(claves, todas):
    """['iphone','android',…] → 'los 7 celulares y el iPad' (en palabras de todos los días)."""
    claves = [c for c in claves if c in DISPOSITIVOS]
    if set(claves) >= set(todas) and len(todas) > 3:
        return f"las {len(todas)} pantallas"
    partes, resto = [], list(claves)
    for tipo, (uno, varios) in GRUPO_TXT.items():
        del_tipo = [c for c in todas if DISPOSITIVOS[c][5] == tipo]
        if len(del_tipo) > 1 and set(del_tipo) <= set(resto):
            partes.append(f"los {len(del_tipo)} {varios}" if tipo != "tableta" else f"las {len(del_tipo)} {varios}")
            resto = [c for c in resto if c not in del_tipo]
    partes += [CORTO.get(c, c) for c in resto]
    if len(partes) > 4:
        return f"{len(claves)} pantallas"
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def problemas_principales(resultados, n=3):
    """Los errores agrupados por tipo (no por elemento), del que pega en más pantallas al que menos."""
    por_id = {}
    for _, d in resultados:
        for hz in d.get("hallazgos", []):
            if hz["gravedad"] != "error":
                continue
            g = por_id.setdefault(hz["id"], {"titulo": hz["titulo"], "disp": set(), "selectores": set(), "ej": hz})
            g["disp"].add(d["clave"])
            g["selectores"].add(hz.get("selector", ""))
    # la causa de fondo primero (sin viewport, todo lo demás sale chico y de lado)
    prioridad = {"carga-fallida": 0, "pantalla-vacia": 0, "viewport-falta": 1, "viewport-ancho": 1,
                 "pagina-encogida": 2, "scroll-horizontal": 2, "contenido-cortado": 3, "desborda-ancho": 3}
    for i, g in por_id.items():
        g["id"] = i
    orden = sorted(por_id.values(), key=lambda g: (-len(g["disp"]), prioridad.get(g["id"], 5), -len(g["selectores"])))
    return orden[:n] if n else orden


def frase_problema(g, todas):
    cuantos = len([x for x in g["selectores"] if x])
    t = g["titulo"]
    if cuantos > 1:
        t = f"{t} ({cuantos} elementos)"
    return f"{t}: en {donde(sorted(g['disp'], key=list(DISPOSITIVOS).index), todas)}"


def hoja(resultados, salida: Path, nombre_archivo="hoja.png", url=""):
    """La hoja del veredicto: cada pantalla con su marco verde (bien) o rojo (con errores), agrupadas en
    celulares / tabletas / compus, el marcador «N de 15 bien» y lo más grave en palabras simples."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    if not resultados:
        return None
    todas = [d["clave"] for _, d in resultados]
    bien = sum(1 for _, d in resultados if n_errores(d) == 0 and not d.get("carga_fallida"))
    ANCHO_MAX, M, ALTO = 2560, 56, {"telefono": 600, "tableta": 520, "compu": 400}
    secciones = []
    for tipo, (_, varios) in GRUPO_TXT.items():
        piezas = []
        for carp, d in resultados:
            f = carp / "pantalla.png"
            if d.get("tipo") != tipo or not f.exists():
                continue
            im = Image.open(f).convert("RGB")
            alto = ALTO[tipo] if im.width <= im.height else int(ALTO[tipo] * 0.62)
            im = im.resize((max(1, int(im.width * alto / im.height)), alto))
            piezas.append((im, d))
        if piezas:
            secciones.append((varios.capitalize(), piezas))
    # repartir cada sección en filas
    G = 30
    filas_por_sec = []
    for titulo, piezas in secciones:
        filas, fila, ancho = [], [], 0
        for p in piezas:
            if fila and ancho + p[0].width + G > ANCHO_MAX - 2 * M:
                filas.append(fila); fila, ancho = [], 0
            fila.append(p); ancho += p[0].width + G
        filas.append(fila)
        filas_por_sec.append((titulo, filas))
    W = max(sum(p[0].width + G for p in fl) - G for _, fls in filas_por_sec for fl in fls) + 2 * M
    W = max(W, 1500)
    principales = problemas_principales(resultados)
    CAB, PIE_NOMBRE, SEC = 250, 92, 70
    H = CAB + sum(SEC + sum(max(p[0].height for p in fl) + PIE_NOMBRE + 26 for fl in fls) for _, fls in filas_por_sec)
    H += 110 + 64 * max(1, len(principales)) + 40
    L = Image.new("RGB", (W, H), PAPEL)
    d = ImageDraw.Draw(L)
    # cabecera
    d.text((M, 46), "Tu página en " + (f"{len(todas)} pantallas" if len(todas) > 1 else "1 pantalla"), fill=TINTA, font=fuente(64))
    sub = (url[:90] + ("…" if len(url) > 90 else "")) + f"   ·   {dt.datetime.now():%d/%m/%Y %H:%M}"
    d.text((M, 132), sub, fill=GRIS, font=fuente(28, False))
    marcador = f"{bien} de {len(todas)} bien"
    fm = fuente(54)
    wm = d.textlength(marcador, font=fm)
    col = VERDE if bien == len(todas) else ROJO
    d.rounded_rectangle([W - M - wm - 64, 46, W - M, 146], 50, fill=col)
    d.text((W - M - wm - 32, 66), marcador, fill=(255, 255, 255), font=fm)
    y = CAB
    for titulo, filas in filas_por_sec:
        d.text((M, y), titulo.upper(), fill=GRIS, font=fuente(30))
        y += SEC
        for fl in filas:
            x, alto_fila = M, max(p[0].height for p in fl)
            for im, dat in fl:
                e = n_errores(dat)
                ok = e == 0 and not dat.get("carga_fallida")
                c = VERDE if ok else ROJO
                d.rounded_rectangle([x - 9, y - 9, x + im.width + 9, y + im.height + 9], 22, fill=c)
                L.paste(im, (x, y))
                ny = y + im.height + 22
                nombre = CORTO.get(dat["clave"], dat["clave"])
                fn = fuente(28)
                while d.textlength(nombre, font=fn) > im.width + 10 and fn.size > 16:
                    fn = fuente(fn.size - 2)
                d.text((x, ny), nombre, fill=TINTA, font=fn)
                estado = "Bien" if ok else (f"{e} error" + ("es" if e != 1 else "")) if e else "No cargó"
                d.text((x, ny + 36), estado, fill=c, font=fuente(26))
                x += im.width + G
            y += alto_fila + PIE_NOMBRE + 26
    # lo más grave
    y += 10
    d.text((M, y), "LO MÁS GRAVE" if principales else "RESULTADO", fill=GRIS, font=fuente(30))
    y += 56
    if not principales:
        d.text((M, y), "Nada roto: se ve y se usa bien en todas. Igual mira las capturas por si algo se ve feo.", fill=VERDE, font=fuente(34))
    for i, g in enumerate(principales, 1):
        d.ellipse([M, y + 2, M + 44, y + 46], fill=ROJO)
        d.text((M + 14 if i < 10 else M + 6, y + 6), str(i), fill=(255, 255, 255), font=fuente(30))
        txt = frase_problema(g, todas)
        ft = fuente(34, False)
        while d.textlength(txt, font=ft) > W - 2 * M - 70 and len(txt) > 20:
            txt = txt[:-2]
        if txt != frase_problema(g, todas):
            txt = txt.rstrip() + "…"
        d.text((M + 64, y + 4), txt, fill=TINTA, font=ft)
        y += 64
    L = L.crop((0, 0, W, min(H, y + 40)))
    destino = salida / nombre_archivo
    L.save(destino, optimize=True)
    return destino


# ---------------------------------------------------------------- informe
ORDEN = {"error": 0, "aviso": 1, "info": 2}


def informe(resultados, salida: Path, url, ruta):
    todas = [d["clave"] for _, d in resultados]
    bien = [d["clave"] for _, d in resultados if n_errores(d) == 0 and not d.get("carga_fallida")]
    mal = [c for c in todas if c not in bien]
    principales = problemas_principales(resultados, n=5)
    lineas = [f"# Revisión en {len(resultados)} pantallas — {ruta or '/'}", "",
              f"- Página: {url}", f"- Fecha: {dt.datetime.now():%Y-%m-%d %H:%M}", ""]
    # En resumen (para contarle a la persona, en palabras simples)
    lineas += ["## En resumen", "", f"**{len(bien)} de {len(todas)} pantallas bien** (sin errores)."]
    if bien:
        lineas.append(f"- ✓ Bien: {donde(bien, todas)}.")
    if mal:
        lineas.append(f"- ✗ Con errores: {donde(mal, todas)}.")
    if principales:
        lineas += ["", "**Lo más grave** (de lo que pega en más pantallas a lo que menos):"]
        lineas += [f"{i}. {frase_problema(g, todas)}." for i, g in enumerate(principales, 1)]
    else:
        lineas += ["", "No encontré nada roto que se pueda medir. Igual mira las capturas: los números no ven si algo se ve feo o encimado."]
    tel = next((d for _, d in resultados if d.get("tipo") == "telefono"), None)
    if tel and (tel.get("peso") or {}).get("bytes"):
        lineas.append(f"\nPeso de la página en celular: {kb(tel['peso']['bytes'])} · tardó {tel.get('carga_s', '?')} s en cargar aquí (con wifi).")
    lineas.append("")
    # Resumen por dispositivo
    lineas += ["## Por pantalla", "",
               "| Pantalla | Medida | Motor | Errores | Avisos | Peso | Consola |", "|---|---|---|---|---|---|---|"]
    for carp, d in resultados:
        e = n_errores(d)
        a = sum(1 for x in d["hallazgos"] if x["gravedad"] == "aviso")
        lineas.append(f"| {'✓' if d['clave'] in bien else '✗'} {d['nombre']} | {d['ancho']}×{d['alto']} | {d['motor']} | {e} | {a} | "
                      f"{kb((d.get('peso') or {}).get('bytes'))} | {len(d['consola'])} |")
    lineas.append("")
    # Agrupar: mismo problema en varios dispositivos; y si un tipo sale en muchos elementos, uno solo con ejemplos
    grupos = {}
    for carp, d in resultados:
        for hz in d["hallazgos"]:
            k = (hz["id"], hz.get("selector", ""))
            g = grupos.setdefault(k, {"hz": hz, "disp": []})
            g["disp"].append(d["clave"] + (f" [#{hz['marca']}]" if hz.get("marca") else ""))
    por_id = {}
    for (i, sel), g in grupos.items():
        por_id.setdefault(i, []).append(g)
    for grav in ("error", "aviso", "info"):
        items = [gs for gs in por_id.values() if gs[0]["hz"]["gravedad"] == grav]
        if not items:
            continue
        titulo = {"error": "🔴 Errores (arreglar)", "aviso": "🟠 Avisos (revisar)", "info": "🔵 Para saber"}[grav]
        lineas += [f"## {titulo}", ""]
        items.sort(key=lambda gs: (-max(len(g["disp"]) for g in gs), gs[0]["hz"]["id"]))
        for gs in items:
            gs.sort(key=lambda g: -len(g["disp"]))
            if len(gs) > 3:   # muchos elementos con el mismo problema: uno solo, con 3 ejemplos
                disp = sorted({x.split(" [")[0] for g in gs for x in g["disp"]}, key=list(DISPOSITIVOS).index)
                lineas.append(f"- **{gs[0]['hz']['titulo']}** — {len(gs)} elementos")
                for g in gs[:3]:
                    lineas.append(f"  - `{g['hz'].get('selector', '')}` — {g['hz']['detalle']}")
                lineas.append(f"  - …y {len(gs) - 3} más (todos marcados en `marcado.png`)")
                lineas.append(f"  - En: {', '.join(disp)}")
                continue
            for g in gs:
                hz = g["hz"]
                sel = f" — `{hz['selector']}`" if hz.get("selector") else ""
                lineas.append(f"- **{hz['titulo']}**{sel}")
                lineas.append(f"  - {hz['detalle']}")
                lineas.append(f"  - En: {', '.join(g['disp'])}")
        lineas.append("")
    # Consola y archivos rotos
    errs = {}
    for carp, d in resultados:
        for c in d["consola"] + d["fallidas"]:
            errs.setdefault(c, []).append(d["clave"])
    if errs:
        propios = {c: d for c, d in errs.items() if not c.startswith("[terceros")}
        ajenos = {c: d for c, d in errs.items() if c.startswith("[terceros")}
        if propios:
            lineas += ["## ⚠️ Errores de consola / archivos que no cargan (de la página)", ""]
            for c, ds in list(propios.items())[:25]:
                lineas.append(f"- `{c}` — en {len(ds)} dispositivo(s)")
            lineas.append("")
        if ajenos:
            lineas += ["## Errores de scripts de terceros (Shopify, apps, analítica): normalmente no son nuestros", ""]
            for c, ds in list(ajenos.items())[:10]:
                lineas.append(f"- `{c}` — en {len(ds)} dispositivo(s)")
            lineas.append("")
    # Qué probar con el dedo
    inv = resultados[0][1].get("inventario", {}) if resultados else {}
    lineas += ["## 👆 Qué hay que probar a mano (funcionamiento)", "",
               "El script mide; no toca. Esto es lo interactivo que encontró en la página:", ""]
    for k, v in inv.items():
        if v:
            lineas.append(f"- {k}: {v}")
    lineas += ["", "Pruébalo con `scripts/tocar.py` en un teléfono, una tableta y la compu.", "",
               "## 📁 Archivos", "", "- `hoja.png` — el veredicto: cada pantalla con marco verde (bien) o rojo (errores) y lo más grave",
               "- `<dispositivo>/pantalla.png` — lo que se ve al abrir",
               "- `<dispositivo>/completa.png` — la página entera",
               "- `<dispositivo>/marcado.png` — la página entera con los problemas numerados",
               "- `<dispositivo>/datos.json` — todo lo medido", ""]
    (salida / "informe.md").write_text("\n".join(lineas), encoding="utf-8")
    resumen = {d["clave"]: {"errores": n_errores(d),
                            "avisos": sum(1 for x in d["hallazgos"] if x["gravedad"] == "aviso"),
                            "ids": sorted({x["id"] for x in d["hallazgos"]})} for _, d in resultados}
    (salida / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return salida / "informe.md"


# ---------------------------------------------------------------- main
def _trabajador(cola, base_por_ruta, args, resultados, candado, avisos):
    """Un navegador propio por hilo (Playwright no se comparte entre hilos): así se revisan varias pantallas a la vez."""
    with sync_playwright() as pw:
        navegadores = {"chromium": pw.chromium.launch(args=args_navegador())}
        if args.motor in ("auto", "webkit"):
            try:
                navegadores["webkit"] = pw.webkit.launch()
            except Exception:
                if args.motor == "webkit":
                    with candado:
                        avisos.add("WebKit no está instalado: python3 -m playwright install webkit")
                elif not args._solo_compus:
                    with candado:
                        avisos.add("iPhone/iPad se miden con el motor de Chrome (WebKit de Playwright no está instalado; "
                                   "para Safari real usa safari.py).")
        while True:
            try:
                ruta, c, url, carpeta = cola.get_nowait()
            except queue.Empty:
                break
            t = time.time()
            try:
                d = revisar_dispositivo(pw, navegadores, c, url, carpeta, args)
                if d.get("carga_fallida"):
                    with candado:
                        print(f"  ↻ {c}: la carga falló o la pantalla salió vacía; reintento una vez…", flush=True)
                    d = revisar_dispositivo(pw, navegadores, c, url, carpeta, args)
            except Exception as e:
                with candado:
                    print(f"  ✗ {c}: {str(e)[:300]}", flush=True)
                continue
            e = n_errores(d)
            a = sum(1 for x in d["hallazgos"] if x["gravedad"] == "aviso")
            with candado:
                resultados[(ruta, c)] = (carpeta, d)
                print(f"  {'✓' if not e else '✗'} {c:16} {d['ancho']}×{d['alto']:<5} {d['motor']:8} "
                      f"errores {e:2}  avisos {a:2}  consola {len(d['consola'])}  ({time.time()-t:.1f}s)", flush=True)
        for b in navegadores.values():
            b.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("objetivo")
    ap.add_argument("--dispositivos", default="completo")
    ap.add_argument("--salida")
    ap.add_argument("--ruta", action="append")
    ap.add_argument("--esperar", type=int, default=1200)
    ap.add_argument("--timeout", type=int, default=45)
    ap.add_argument("--red-lenta", action="store_true")
    ap.add_argument("--motor", default="auto", choices=["auto", "chromium", "webkit"])
    ap.add_argument("--sin-scroll", action="store_true")
    ap.add_argument("--alto-max", type=int, default=14000)
    ap.add_argument("--estado", help="cookies de sesión guardadas con sesion.py (páginas con login / tienda privada)")
    ap.add_argument("--cookies", default="dejar", choices=["dejar", "rechazar"],
                    help="rechazar = pulsa 'Rechazar' en el banner de cookies antes de medir (la opción más privada)")
    ap.add_argument("--esperar-a", dest="esperar_a", help="expresión JS que debe ser verdadera antes de medir, p. ej. \"window.escenaLista === true\"")
    ap.add_argument("--a-la-vez", dest="a_la_vez", type=int, default=0,
                    help="cuántas pantallas se revisan a la vez (por defecto según la compu, máx. 4; 1 = una por una, para 3D pesados)")
    args = ap.parse_args()
    if sync_playwright is None:
        raise SystemExit(entorno.mensaje_falta("Playwright (el navegador con el que se revisa)"))

    base, _ = resolver_objetivo(args.objetivo)
    claves = resolver(args.dispositivos)
    args._solo_compus = all(DISPOSITIVOS[c][4] != "ios" for c in claves)
    if args._solo_compus and args.motor == "auto":
        args.motor = "chromium"
    salida_raiz = Path(args.salida or f"revision-movil/{dt.datetime.now():%Y-%m-%d_%H%M%S}").expanduser().resolve()
    rutas = args.ruta or [None]
    a_la_vez = args.a_la_vez or max(1, min(4, (os.cpu_count() or 2) // 2))
    a_la_vez = max(1, min(a_la_vez, len(claves) * len(rutas)))

    cola, plan = queue.Queue(), []
    for ruta in rutas:
        url = urljoin(base, ruta.lstrip("/")) if ruta else base
        salida = salida_raiz / slug(ruta) if len(rutas) > 1 else salida_raiz
        salida.mkdir(parents=True, exist_ok=True)
        plan.append((ruta, url, salida))
        for c in claves:
            cola.put((ruta, c, url, salida / c))
    inicio = time.time()
    print(f"\n▶ {plan[0][1]}" + (f" (+{len(plan) - 1} páginas más)" if len(plan) > 1 else "") +
          f"\n  {len(claves)} pantallas, {a_la_vez} a la vez · guardando en {salida_raiz}", flush=True)
    resultados, candado, avisos = {}, threading.Lock(), set()
    hilos = [threading.Thread(target=_trabajador, args=(cola, None, args, resultados, candado, avisos), daemon=True)
             for _ in range(a_la_vez)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    for a in sorted(avisos):
        print(f"  ({a})")
    if any("WebKit no está instalado: python3" in a for a in avisos):
        raise SystemExit(1)

    for ruta, url, salida in plan:
        res = [resultados[(ruta, c)] for c in claves if (ruta, c) in resultados]
        if not res:
            print(f"\n  ✗ No se pudo revisar {url} en ninguna pantalla.")
            continue
        h = hoja(res, salida, url=url)
        inf = informe(res, salida, url, ruta)
        todas = [d["clave"] for _, d in res]
        bien = [d["clave"] for _, d in res if n_errores(d) == 0 and not d.get("carga_fallida")]
        print(f"\n  RESULTADO{' ' + ruta if ruta else ''}: {len(bien)} de {len(todas)} pantallas bien")
        for i, g in enumerate(problemas_principales(res), 1):
            print(f"   {i}. {frase_problema(g, todas)}")
        print(f"  hoja:    {h}\n  informe: {inf}")
    print(f"\nListo en {time.time() - inicio:.0f} s. Lee el informe y MIRA las capturas: los números no ven si algo se ve encimado o feo.")


def _aviso_version():
    """Al terminar, revisa en silencio si hay versión nueva de la skill (máx. 1 vez al día)."""
    try:
        import importlib.util
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "version.py")
        spec = importlib.util.spec_from_file_location("dak_version", ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        modulo.avisar()
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    finally:
        _aviso_version()
