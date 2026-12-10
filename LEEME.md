# Kuruf, asistente de voz accesible

Kuruf es un asistente de voz en español (y desde la 0.2.4 también en inglés), pensado desde el principio para personas ciegas o con baja visión.
Funciona con NVDA en Windows y con Orca en Linux, solo con teclado y voz, y **sin enviar tu voz a internet**:
la voz se convierte en texto dentro de tu computador, con Vosk.

Versión actual: **0.2.10** (en pruebas).

## El nombre: Kuruf (provisorio)

Desde la versión 0.2.5 el asistente se llama **Kuruf** (se escribe K-u-r-u-f, sin diéresis). Viene del
mapudungun, la lengua del pueblo mapuche: **"kürüf"** significa "viento", y **"kürüf ñi zugun"** es "la voz
o el habla del viento". Antes se llamaba "Asistente de voz".

**Es un nombre provisorio.** Por respeto: el nombre viene de la lengua mapuche y **se consultará con
organizaciones mapuche antes de usarlo como nombre definitivo**. Si la consulta no lo aprueba, se cambiará.

Si le preguntas "cómo te llamas" o "quién eres", responde: "Me llamo Kuruf, que viene de kürüf, viento en
mapudungun, la lengua mapuche. Es un nombre provisorio."

## Cómo se usa

- **Para hablar:** doble toque en Control derecho, manteniéndolo apretado en el segundo toque. Suena un
  chasquido y Kuruf escucha mientras la tecla esté apretada.
- **Un toque** en Control derecho calla a Kuruf.
- **Atajos con Control derecho** (se pueden cambiar en la configuración):
  - F11: dice el programa y el nombre de la ventana (por ejemplo "Brave: Gmail").
  - F12: abre una consola para escribir órdenes.
  - Insert (o Bloq Mayús, si NVDA usa Insert): abre la configuración.
  - R: lee recomendaciones y órdenes.
  - Escape: cancela lo que esté esperando o pregunta si quieres cerrar.
  - Shift + Q: cierra Kuruf.
  - T: abre el tutorial con los comandos básicos.
  - M: cambia al siguiente micrófono; Shift + M, al anterior (desde 0.2.9). Desde 0.2.10 también cambia el
    micrófono de Windows. Los programas con un micrófono fijo en su configuración (NVDA, Zoom, OBS) siguen con el suyo.
  - F9: cambia a la siguiente salida de sonido; Shift + F9, a la anterior (desde 0.2.9). La voz de NVDA
    puede seguir saliendo por la salida elegida en la configuración de NVDA.
- Si el programa del frente se abrió **como administrador** (por ejemplo una PowerShell elevada), Windows no
  deja que Kuruf reciba sus teclas: cambia de ventana con Alt + Tab y vuelve a intentarlo.
- Di **"ayuda"** para escuchar las órdenes, o **"tutorial"** para el tutorial.
- El **tutorial** se abre al instalar y cada vez que arranca Kuruf, hasta que marques
  "No volver a mostrar este tutorial al iniciar".
- **Idioma:** español o inglés. Se elige al instalar (o en la configuración, "Idioma / Language").
- **Ícono:** una letra K. Junto al reloj se ve blanca con el tema oscuro o el alto contraste de Windows, y negra
  con el tema claro; cambia sola si cambias el tema.

## Qué puede hacer

- Abrir programas y carpetas permitidas, dictar texto, volumen, batería, leer el título, la selección y lo copiado.
- Abrir lugares del sistema (desde 0.2.10): "abre el panel de control", "ir a descargas", "muéstrame la papelera",
  la configuración de sonido, red, Bluetooth, pantalla y más. Di "qué lugares puedo abrir". La lista está en `lugares.ini`.
- Responder diálogos (desde 0.2.10): "acepta", "sí", "no", "cancela", "haz clic en guardar", "qué botones hay".
  Los botones de pagar, comprar, borrar o enviar se preguntan antes y solo se aprietan con Control derecho + Enter.
- Mientras Kuruf escucha, la música y los videos bajan al 20 % y vuelven al terminar (NVDA nunca baja).
- Fechas dichas de forma natural ("qué día cae el 20 de diciembre", "cuántos días faltan para Navidad")
  y feriados de Chile.
- Agenda propia con avisos ("recuérdame el martes a las 10 ir al médico"), que se puede exportar a un archivo .ics.
- Calculadora ("cuánto es 25 por 4").
- "Qué significa [palabra]", con el Wikcionario.
- Dictar en cualquier casilla de texto con Control derecho + Barra espaciadora (desde 0.2.6).
- Buscar archivos ("busca mis fotos de diciembre") y saber la ruta, el tamaño o el formato del archivo marcado.
- Buscar en internet y preguntar a Wikipedia ("quién fue Violeta Parra").
- Redes y Wi-Fi, Bluetooth, salida de sonido y micrófonos por voz.
- En la configuración avanzada (todo apagado de fábrica): clima, calidad del aire, monedas, noticias, podcasts,
  radios y farmacias de turno.
- Saludo al iniciar, despedidas, chistes, recetas chilenas y un poco de música.

Preparado, pero todavía **sin conectar**: inteligencias artificiales (DeepSeek, Hugging Face y otras),
calendarios (Google Calendar, Outlook, iCloud y CalDAV), bolsa, sismos, transporte, deportes, traductor y correo.

## Instalar

- **Windows (10 y 11, de 64 bits):** descarga el instalador `Kuruf-0.2.10-instalador.exe` y ábrelo con doble clic.
  Es un solo archivo que lo trae todo (programa, Python, reconocimiento de voz, sonidos y NVDA); no hace falta
  instalar nada antes. El instalador habla, y lo primero es elegir el idioma. Como el programa todavía no está firmado, Windows puede mostrar "Windows protegió su PC": elige
  "Más información" y luego "Ejecutar de todas formas".
  Si ya tenías el "Asistente de voz" (0.2.4 o anterior), el instalador lo actualiza: no quedan dos programas,
  y la primera vez Kuruf copia tu configuración desde `%APPDATA%\AsistenteVoz` a `%APPDATA%\Kuruf` (la carpeta
  vieja no se borra: puedes borrarla a mano).
- **Windows portable (pendrive):** descomprime `Kuruf-0.2.10-portable.zip` en el pendrive y abre
  `Kuruf.exe`. No se instala nada: tus datos quedan en la carpeta `datos` del pendrive. Para quitarlo,
  borra la carpeta.
- **Debian 13 (Trixie):** usa la carpeta para pendrive (`instalar-asistente`) o instala el paquete
  `kuruf_0.2.10-1_amd64.deb` (reemplaza al paquete anterior, `asistente-voz`).
  Si el doble clic no funciona desde el pendrive, aprieta Control + Alt + T y escribe
  `bash /media/*/*/instalar-asistente.sh` (ver el LEEME.txt de la carpeta).

**Desinstalar sin perder tus datos (desde 0.2.7):** el desinstalador de Windows pregunta si borrar tus datos, con
"No" elegido; en modo silencioso nunca los borra. En Linux, `sudo apt remove kuruf` (y también `purge`) deja
`~/.config/kuruf` intacta.

## Probar desde el código

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r dependencias.txt
.venv\Scripts\python.exe iniciar.pyw
```

Los modelos de Vosk (vosk-model-small-es-0.42 y, para el inglés, vosk-model-small-en-us-0.15) van en la carpeta `modelos/`; no se sube a GitHub por su tamaño.
Para probar sin micrófono: `iniciar-modo-texto.bat`. Pruebas automáticas:

```
.venv\Scripts\python.exe -m unittest discover -s pruebas
```

## Documentos

- arquitectura.md: cómo está hecho.
- PRIVACIDAD.md: qué datos usa y dónde quedan (casi todo queda en tu equipo).
- PERMISOS.txt: qué puede hacer en tu computador.
- LICENCIAS.md y CREDITOS.md: licencias y agradecimientos.
- version-0.2.10.md y version-0.2.9.md: lo nuevo de las últimas versiones. sonidos.md: qué significa cada sonido.

## Licencia

Software libre, con licencia **GPL 2 o posterior** (ver COPYING). Se entrega sin ninguna garantía.
Las donaciones son voluntarias y nunca bloquean ninguna función.

Para enviar un error o un comentario, usa "Ayuda y contacto" en la configuración o abre un "Issue" en este repositorio.
