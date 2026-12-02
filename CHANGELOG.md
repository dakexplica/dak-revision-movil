# Qué cambió

## 1.3.2
- **Aviso de versión más transparente:** solo lee el `version.json` público de esta skill en github.com/dakexplica, no manda ningún dato tuyo y lo explica al principio del script. Ya no guarda nada más que la fecha de revisión (y la versión a la que dijiste «ahora no»), sin tocar lo demás de tu archivo de ajustes. Los escáneres de seguridad ya no lo marcan como fuga de datos.
- El comando de instalación lleva versión fija (`npx skills@1.9.1 add …`).

## 1.3.1
- **Windows:** el Paso 0 y las revisiones ya no se caen al empezar cuando Claude las corre (la consola de Windows no aceptaba las palomitas ✓ ni las eñes).

## 1.3.0
- **3 veces más rápida:** revisa varias pantallas a la vez. Las 15 en unos 20 segundos (antes, 1 a 1½ minutos) y la prueba con el dedo en 4 aparatos en unos 10 (antes, más de 30).
- **El resultado se entiende de un vistazo:** la hoja ahora marca cada pantalla en verde (bien) o rojo (con errores), las agrupa en celulares, tabletas y compus, pone el marcador «N de 15 bien» y lo más grave en palabras simples. El informe empieza con «En resumen».
- **Antes y después más claro:** los aparatos lado a lado, con el marcador «1 de 4 bien → 4 de 4 bien» y cuántos errores menos.
- **Menos falsas alarmas:** ya no marca como error lo que está bien hecho (links de texto con aire alrededor, botones de icono con el texto escondido a propósito, la etiqueta viewport en una compu). En cambio, si la página se ve encogida en el celular, mide los botones al tamaño en que de verdad se ven.
- **Se instala sin tropiezos:** el Paso 0 instala en un espacio propio de la skill, así funciona también con el Python de Homebrew o de Linux que antes daba «externally-managed-environment». Baja menos (unos 150 MB) y nunca toca tu Python.
- **Todo gratis, por escrito:** la skill nunca usa servicios de pago ni en la nube, y si algo costara te pregunta antes.
- En Windows las imágenes ya salen con letra de buen tamaño.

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
