# Pase final en Safari real (iPhone y iPad)

`revisar.py` y `tocar.py` usan el motor de Chrome. Para Android es lo mismo que Chrome en Android, pero **Safari de iPhone y de iPad es otro motor** con sus propias manías. Si tienes una Mac con Xcode, trae simuladores de iPhone y iPad con el Safari de verdad, gratis.

## Cuándo hacerlo
Siempre que la página tenga **formularios, barras fijas, secciones a pantalla completa, video, 3D/WebGL o animaciones de scroll**, o cuando el problema que reportaron fuera de iPhone. Si la usan (o la pueden usar) **como app desde el icono de inicio**, haz además el «Modo app» (sección 2b). Para una landing simple sin nada de eso, basta con `revisar.py`.

## 1. Primera pantalla en varios simuladores (automático)
```bash
python3 ~/.claude/skills/dak-revision-movil/scripts/safari.py <url|archivo.html> \
  --salida /tmp/revision-movil/<proyecto>/safari --esperar 8 --apagar
```
Por defecto abre iPhone 17e, iPhone 17 Pro Max, iPad mini e iPad Air 11". La primera vez que arranca, el simulador tarda 1-3 minutos; luego, segundos. `localhost` funciona tal cual (el simulador comparte la red de la Mac).

Qué mirar en las capturas:
- **La barra de direcciones flotante de iOS 26** (abajo) tapa unos 80 px: ¿queda debajo un botón, un precio o el banner de cookies?
- La muesca o Isla Dinámica arriba, en páginas a pantalla completa.
- Diferencias contra la captura de Chrome del mismo tamaño: fuentes, `backdrop-filter`, sombras, 3D y video.
- La primera vez Safari puede mostrar una burbuja de ayuda ("Accede a tus marcadores…"): no es de la página, ignórala o ciérrala.

## 2. Tocar en Safari real
Usa la herramienta del Simulador de iOS (`mcp__Claude_Code_iOS_Simulator__control`):
- `attach` para abrir el panel en vivo (si el usuario quiere mirar),
- `tap` / `swipe` / `text` / `press_key` / `rotate` / `screenshot` en puntos del dispositivo,
- `open_url` para abrir otra URL.

Guion mínimo: bajar con `swipe` de abajo hacia arriba hasta el final, tocar el menú y el botón principal, tocar un campo de texto (¿hace zoom? ¿el teclado tapa el campo o la barra fija se sube encima?) y girar con `rotate`.

Si esa herramienta no está disponible, usa `xcrun simctl openurl <udid> <url>` y `xcrun simctl io <udid> screenshot archivo.png`, y deja anotado que la parte táctil en Safari no se pudo probar.

## 2b. Modo app: abierta desde el icono de inicio
Desde iOS 26, **cualquier** página que alguien agregue al inicio se abre como app: sin barra de Safari, con la franja de la hora arriba y la rayita de gestos abajo. Es otra forma de verla, con sus propios fallos (franja de arriba de otro color, reloj encima del título, barra de abajo con hueco), y **ni `revisar.py` ni una pestaña normal de Safari los enseñan**. Hazlo siempre que la página tenga cabecera o barra de navegación abajo, o que la gente la use desde el icono (paneles, apps de equipo, portales de socios), y siempre que el informe marque algo `app-…`. Una revisión completa son las **dos**: la página en el navegador y la app desde el icono.

Pasos (comprobados en iPhone 17 Pro con iOS 26.5 en español; puntos para `tap` en ese simulador, de 402×874; en otro modelo, mira la captura y ajusta):
1. `open_url` con la página (localhost funciona). La primera carga en un simulador recién prendido puede tardar ~10 s: toma `screenshot` hasta que se vea el contenido. **Mira ya esta captura**: en Safari de iOS 26 una barra de abajo que no está fija queda tapada por la barra flotante de Safari.
2. Toca **«…»** (el círculo a la derecha de la barra de dirección, ≈ 344,816) → **Compartir** (≈ 227,482) → **Ver más** (≈ 333,778) → **Agregar a Inicio** (≈ 131,640). Entre toque y toque espera la animación (si un toque «no hizo nada», toma captura y vuelve a tocar).
3. En la hoja «Agregar a Inicio»: el interruptor **«Abrir como app web»** ya viene encendido; mira el icono y el nombre que propone (sin `apple-touch-icon` sale una letra sobre gris; sin `apple-mobile-web-app-title`, el `<title>` cortado). Toca **Agregar** (≈ 338,110).
4. Ya en la pantalla de inicio, toca el icono nuevo, espera a que cargue y toma `screenshot`. Revisa:
   - **Arriba:** ¿la franja de la hora es del color de la cabecera? ¿el reloj o la batería se montan encima del título o de un botón?
   - **Abajo:** ¿la barra de navegación llega hasta el borde, sin una franja de otro color debajo? ¿sus botones quedan arriba de la rayita de gestos?
   - Baja con `swipe`, abre el menú y toca un botón de la barra de abajo; gira con `rotate` (la muesca queda a un lado).
5. **Después de cada arreglo, borra el icono** (mantenlo presionado en la pantalla de inicio y elige eliminarlo) **y vuelve a agregarlo**: iOS lee las etiquetas de la app (franja de la hora, icono, nombre) solo al agregarla. Si solo recargas, vas a ver lo viejo. Díselo también a la persona al entregar: en su iPhone tiene que quitar el icono y volver a agregarlo.

Qué significa cada cosa y cómo se arregla: `arreglos.md`, «Modo app» (ahí está la tabla de lo que pasa con cada combinación, comprobada en Safari real).

## 3. Android de verdad
No hay emulador de Android instalado (haría falta Android Studio, ~10 GB). Chrome emulado con las medidas y el user-agent de Android cubre el 95 %, porque es el mismo motor. Lo que **no** cubre: Samsung Internet (oscurece páginas por su cuenta), los teclados de Samsung y el rendimiento real de un teléfono de gama media. Si la página es crítica (tienda, 3D), dilo en la entrega: "probado en Android emulado; conviene abrirlo una vez en un Android físico".

## 4. Apagar
`--apagar` apaga los simuladores al final. Si los dejaste prendidos: `xcrun simctl shutdown all`. Cada simulador prendido ocupa 1-2 GB de RAM: si la Mac va justa de memoria, apágalos en cuanto termines.
