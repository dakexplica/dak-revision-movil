# Revisión en 15 pantallas · dak-revision-movil

Una skill de Claude que abre tu página en **15 dispositivos a la vez** (7 celulares, 4 tabletas y 4 compus), la usa como una persona (toca, desliza, abre el teclado, gira), te marca todo lo que se ve mal o no funciona con el dedo, **arregla lo obvio y te pregunta antes de cambiar tu diseño**.

Revisa las **dos formas** en que la gente abre tu página en el iPhone: en el navegador y **como app desde el icono de inicio** (desde iOS 26, «Agregar a Inicio» abre así cualquier página). Ahí detecta y arregla la franja de la hora que no se rellena del color de tu cabecera, el reloj encima del título y la barra de abajo que no llega hasta el borde.

También revisa que **se sienta fluida**, no solo que funcione: que nada brinque al llegar a una sección, que un 3D no dé latigazo al aparecer, que el teclado del iPhone no se abra solo ni baje toda la página, que las ventanas de guardar o compartir no se pierdan al moverte, y que compartir una imagen funcione bien en iPhone y Android.

Incluye una **mini guía interactiva** de unos 5 minutos (3 pasos) que te acompaña mientras revisas tu primera página.

Hecha por [@dakexplica](https://www.tiktok.com/@dakexplica) · Gratis.

## Lo que necesitas
- **Claude Code** (o la app de Claude con skills).
- **Python 3.9 o más nuevo.**
- Playwright y su navegador Chromium, y Pillow. No te preocupes: la skill revisa si los tienes y, **con tu permiso**, instala lo que falte (gratis, unos 150 MB, en un espacio propio que no toca tu Python).
- Opcional: **ffmpeg** (para revisar videos) y **Xcode** en Mac (para probar en el Safari real de iPhone y iPad).

## Instálala

**Con Claude Code**, pega esto:

```
Instala la skill dakexplica/dak-revision-movil con `npx skills@1.9.1 add dakexplica/dak-revision-movil`, revisa con su Paso 0 si me falta algo (pídeme permiso antes de instalar) y cuando esté lista, pregúntame si quiero la guía.
```

O el comando directo:

```bash
npx skills@1.9.1 add dakexplica/dak-revision-movil
```

**¿Usas solo el chat normal de Claude?** Esta skill necesita **Claude Code** (la pestaña **Code** de la app de Claude, la Terminal o VS Code), porque abre tu página en tu compu. En el chat normal no funciona.

## Actualizaciones
Esta skill **no se actualiza sola**, pero te avisa. Cuando empiezas a usarla, mira (en silencio, máximo una vez al día) si hay una versión nueva en este repositorio. **Si no la hay, no dice nada.** Si la hay, al final de lo que le pediste te avisa en una línea y te pregunta si la actualiza; si dices «ahora no», no vuelve a mencionar esa versión. Nunca descarga nada sin tu permiso. Lo que cambia en cada versión está en [CHANGELOG.md](CHANGELOG.md).

También puedes actualizarla tú cuando quieras: dile a Claude «actualiza la skill dak-revision-movil» o vuelve a correr `npx skills@1.9.1 add dakexplica/dak-revision-movil`, o descarga el `.zip` más reciente en **Releases**.

## Comprueba que funciona

```
Usando la skill dak-revision-movil, revisa la página de ejemplo de la skill
```

En menos de un minuto debes ver la hoja con las 15 pantallas (verde = bien, rojo = con errores), el marcador «4 de 15 bien» y lo más grave en palabras simples.

## Lo que te entrega
- `hoja.png`: el veredicto de un vistazo: tus 15 pantallas con marco verde (bien) o rojo (con errores), el marcador «N de 15 bien» y lo más grave en palabras simples.
- Capturas de cada dispositivo con los problemas numerados.
- Un informe en español: qué se ve mal, en qué aparatos y cómo arreglarlo.
- Los arreglos hechos en tu código (lo obvio) y la pregunta para lo que cambia tu diseño.
- Un antes y después claro: cada aparato ANTES | DESPUÉS, con el marcador («1 de 4 bien → 4 de 4 bien») y cuántos errores menos.

## Qué es gratis y qué cuesta
La skill es gratis. Corre en tu compu con herramientas gratis (Python, Playwright): nada de servicios de pago ni en la nube, ni cuentas o llaves. Si algún día algo costara, Claude te lo dice antes y te pide permiso. Usa tu plan de Claude como cualquier otra conversación.

## ¿Algo falla?
- **"Falta Playwright" o "no se abre el navegador":** dile a Claude «corre el Paso 0» y acepta instalar lo que falta.
- **Mi página tiene login:** dile «la página tiene login»; se abre una ventana para que entres tú (Claude nunca escribe tu contraseña).
- **La revisión tarda:** la completa tarda menos de un minuto (con 3D, 1–2). Para ir rápido mientras arreglas: «revísala solo en los rápidos» (unos segundos).
- **Mi Python dice «externally-managed-environment»** (Homebrew, Linux): no pasa nada, el Paso 0 instala en un espacio propio de la skill sin tocar tu Python.
- **La tengo agregada al inicio del iPhone y arriba o abajo se ve mal:** dile «la uso como app desde el icono de inicio». Claude la revisa en ese modo, la arregla y te recuerda quitar el icono y volver a agregarlo (el iPhone solo lee esos cambios al agregarla).
- **Quiero la guía otra vez:** «ábreme la guía».

## Licencia
MIT.

Más herramientas gratis: **[dakexplica.derekavelar.com](https://dakexplica.derekavelar.com)** · [github.com/dakexplica](https://github.com/dakexplica)
