# Qué cambió

## 1.2.0
- Revisa que tu página **se sienta fluida** en el celular, no solo que funcione: brincos al llegar a una sección, latigazo al aparecer un 3D (también a pantalla completa), objetos que salen y se esconden muy rápido al deslizar, y tirones al abrir algo.
- El **teclado del iPhone**: que no se abra solo (el «toque fantasma»), que no baje toda la página cuando el campo está en algo pegado, y que el panel suba una sola vez sin que lo de encima crezca y encoja.
- **Ventanas que se pierden** al mover la página (guardar, compartir) y paneles que se quedan encima de la siguiente sección.
- **Dedo apoyado** que seleccionaba toda la zona como texto.
- **Compartir y guardar imágenes:** en iPhone un solo botón «Guardar o compartir» y guardar con el dedo apoyado; en compu y Android, «Descargar».
- Fotos que tardaban en salir al abrir una ficha, y cómo quitar mejor el fondo de una foto en el navegador sin que pese más.
- Cómo encontrar todo esto: el video de tu pantalla cuadro a cuadro, medir si la página brinca, celular lento simulado y teclado simulado.

## 1.1.0
- Revisa tu página también **como app desde el icono de inicio** del iPhone (desde iOS 26 «Agregar a Inicio» abre así cualquier página). Te avisa si arriba la franja de la hora no sale del color de tu cabecera, si el reloj tapa el título o si la barra de abajo no llega hasta el borde, y lo arregla sin cambiar tu diseño.
- Avisa si la barra de navegación de abajo depende del alto de la pantalla (en Safari la tapa su barra flotante) o si no deja espacio a la rayita de gestos.
- Pasos para abrirla como app en el Safari real del simulador, comprobados en iOS 26.5, y el recordatorio de quitar y volver a agregar el icono para ver cada cambio.
- La descripción de la skill ahora cabe en el límite de la app de Claude (1,024 caracteres).

## 1.0.5
- Si tu página ya se ve bien en las 15, te lo dice (no inventa problemas) y la guía te enseña a arreglar con la página de ejemplo.
- Qué hace si solo tienes el link (Wix, Squarespace, editor de Shopify), si usas Windows, si la Mac pide herramientas de desarrollo o si estás en la app de Claude.

## 1.0.4
- Más ligera: revisar si hay versión nueva ya no agrega ningún paso (lo hacen los scripts al terminar, máximo una vez al día; si no hay versión nueva, no dice nada).

## 1.0.3
- Más confiable: el aviso de versión nueva sale en cada uso (lo revisan los propios scripts al terminar, no solo la primera vez).
- Las revisiones de imágenes y videos ya no fallan con «falta Pillow» cuando sí está instalado.

## 1.0.2
- El aviso de versión nueva llega al momento: ya no ve la copia de hace unos minutos que guarda GitHub.

## 1.0.1
- Actualizar ahora es un solo paso y más seguro: Claude usa el comando exacto, comprueba que quedó la versión nueva y nunca actualiza encima de la copia original de quien hizo la skill.

## 1.0.0
- Primera versión pública: revisa tu página en 15 dispositivos, la usa con el dedo, arregla lo obvio y te pregunta antes de cambiar tu diseño. Incluye mini guía de ~5 min y aviso silencioso de versiones nuevas.

> Cada vez que subimos una versión, cambian dos cosas: el número en `version.json` y este archivo. La skill avisa de una versión nueva **solo si existe**; si no hay, no dice nada.
