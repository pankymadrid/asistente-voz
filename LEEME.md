# Asistente de voz accesible

Asistente de voz en español (y desde la 0.2.4 también en inglés), pensado desde el principio para personas ciegas o con baja visión.
Funciona con NVDA en Windows y con Orca en Linux, solo con teclado y voz, y **sin enviar tu voz a internet**:
la voz se convierte en texto dentro de tu computador, con Vosk.

Versión actual: **0.2.4** (en pruebas).

## Cómo se usa

- **Para hablar:** doble toque en Control derecho, manteniéndolo apretado en el segundo toque. Suena un
  chasquido y el asistente escucha mientras la tecla esté apretada.
- **Un toque** en Control derecho calla al asistente.
- **Atajos con Control derecho** (se pueden cambiar en la configuración):
  - F11: dice el programa y el nombre de la ventana (por ejemplo "Brave: Gmail").
  - F12: abre una consola para escribir órdenes.
  - Insert (o Bloq Mayús, si NVDA usa Insert): abre la configuración.
  - R: lee recomendaciones y órdenes.
  - Escape: cancela lo que esté esperando o pregunta si quieres cerrar.
  - T: abre el tutorial con los comandos básicos.
- Di **"ayuda"** para escuchar las órdenes, o **"tutorial"** para el tutorial.
- El **tutorial** se abre al instalar y cada vez que arranca el asistente, hasta que marques
  "No volver a mostrar este tutorial al iniciar".
- **Idioma:** español o inglés. Se elige al instalar (o en la configuración, "Idioma / Language").

## Qué puede hacer

- Abrir programas y carpetas permitidas, dictar texto, volumen, batería, leer el título, la selección y lo copiado.
- Fechas dichas de forma natural ("qué día cae el 20 de diciembre", "cuántos días faltan para Navidad")
  y feriados de Chile.
- Agenda propia con avisos ("recuérdame el martes a las 10 ir al médico"), que se puede exportar a un archivo .ics.
- Calculadora ("cuánto es 25 por 4").
- "Qué significa [palabra]", con el Wikcionario.
- Saludo al iniciar, despedidas, chistes, recetas chilenas y un poco de música.

Preparado, pero todavía **sin conectar**: inteligencias artificiales (DeepSeek, Hugging Face y otras) y
calendarios (Google Calendar, Outlook, iCloud y CalDAV).

## Instalar

- **Windows:** descarga el instalador `AsistenteVoz-0.2.4-instalador.exe` y ábrelo con doble clic. El instalador
  habla, y lo primero es elegir el idioma. Como el programa todavía no está firmado, Windows puede mostrar "Windows protegió su PC": elige
  "Más información" y luego "Ejecutar de todas formas".
- **Windows portable (pendrive):** descomprime `AsistenteVoz-0.2.4-portable.zip` en el pendrive y abre
  `AsistenteVoz.exe`. No se instala nada: tus datos quedan en la carpeta `datos` del pendrive. Para quitarlo,
  borra la carpeta.
- **Debian 13 (Trixie):** usa la carpeta para pendrive (`instalar-asistente`) o instala el paquete .deb.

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

## Licencia

Software libre, con licencia **GPL 2 o posterior** (ver COPYING). Se entrega sin ninguna garantía.
Las donaciones son voluntarias y nunca bloquean ninguna función.

Para enviar un error o un comentario, usa "Ayuda y contacto" en la configuración o abre un "Issue" en este repositorio.
