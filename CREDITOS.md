# Créditos

Kuruf, el asistente de voz accesible, es software libre, bajo la licencia GPL 2 o posterior
(ver COPYING). Copyright (C) 2026 Punky y colaboradores.

## El nombre (desde la versión 0.2.5)

- **Kuruf** viene del **mapudungun**, la lengua del pueblo mapuche: "kürüf" significa "viento", y
  "kürüf ñi zugun" es "la voz o el habla del viento". Agradecemos al pueblo mapuche y a su lengua.
- **Nota de respeto:** es un **nombre provisorio**. Como viene de la lengua mapuche, **se consultará con
  organizaciones mapuche antes de usarlo como nombre definitivo**, y se cambiará si así se pide.

## Proyectos que usa

Usa o se inspira en estos proyectos libres. Gracias a sus autores.

- **NVDA (NonVisual Desktop Access).** De NV Access Limited y colaboradores. GPL 2 o posterior.
  https://www.nvaccess.org — https://github.com/nvaccess/nvda
  - Usamos nvdaControllerClient (LGPL 2.1) para hablar por NVDA, en el asistente y en el instalador.
  - Desde la versión 0.2.2, el instalador para Windows incluye el instalador oficial de NVDA 2026.3.2,
    sin cambios, y lo ofrece cuando el computador no tiene lector de pantalla.
  - Tomamos como referencia sus comandos, su configuración y su inicio automático.
- **Orca.** Proyecto GNOME; copyright de Sun Microsystems, Igalia S.L. y colaboradores. LGPL 2.1 o posterior.
  https://orca.gnome.org — https://gitlab.gnome.org/GNOME/orca
  - Tomamos como referencia sus comandos, su control remoto por D-Bus y sus extensiones.
- **Vosk y el modelo pequeño en español (vosk-model-small-es-0.42).** De Alpha Cephei y AC Technologies LLC. Apache 2.0.
- **Modelo pequeño en inglés de Vosk (vosk-model-small-en-us-0.15), desde la versión 0.2.4.** De Alpha Cephei y
  AC Technologies LLC. Apache 2.0. https://alphacephei.com/vosk/models
  https://alphacephei.com/vosk
  - Incluye Kaldi y OpenFST, ambos Apache 2.0.
- **PortAudio.** De Ross Bencina, Phil Burk y colaboradores. MIT.
- **sounddevice.** De Matthias Geier. MIT.
- **wxPython y wxWidgets.** De Robin Dunn y el equipo de wxPython; wxWidgets de Julian Smart y su equipo. wxWindows Library Licence.
- **pywin32.** De Mark Hammond y colaboradores. PSF y licencias tipo BSD.
- **Python.** De la Python Software Foundation. PSF.
- **Bibliotecas de ejecución de GCC** (dentro de Vosk). De la Free Software Foundation. GPL 3 con la excepción de biblioteca de ejecución de GCC.
- **requests, urllib3, idna, charset-normalizer, certifi, tqdm, srt, websockets, cffi, pycparser, colorama y numpy.** De sus respectivos autores. Licencias MIT, BSD, Apache 2.0 y MPL 2.0; ver la carpeta licencias.

- **dateparser** (desde 0.2.3), de Scrapinghub y colaboradores. BSD. Con python-dateutil (Apache 2.0 y BSD),
  pytz (MIT), regex de Matthew Barnett (Apache 2.0), tzlocal de Lennart Regebro (MIT) y tzdata (Apache 2.0).
- **Wikcionario en español** (desde 0.2.3). Los significados de las palabras vienen de
  https://es.wiktionary.org, escritos por sus colaboradores, con licencia CC BY-SA 4.0.
- **Feriados de Chile** (desde 0.2.3): calculados por el proyecto según las leyes chilenas
  (entre ellas la Ley 19.668 de feriados trasladables).

## Fuentes de datos en internet (desde la versión 0.2.6)

Todas vienen apagadas; se usan solo si se activan en la configuración avanzada (Wikipedia, al preguntar "qué es").

- **Wikipedia en español.** Textos de sus colaboradores, con licencia **CC BY-SA 4.0**. https://es.wikipedia.org
  Kuruf siempre dice "Según Wikipedia".
- **Open-Meteo** (clima y calidad del aire). Datos con licencia **CC BY 4.0**. https://open-meteo.com
- **mindicador.cl** (valor del dólar, euro, UF y UTM), con datos del Banco Central de Chile. https://mindicador.cl
- **Radio Browser** (radios por internet), base de datos libre de la comunidad. https://www.radio-browser.info
- **Ministerio de Salud de Chile** (farmacias de turno). https://midas.minsal.cl

## Herramientas para armar el instalador y el paquete (desde la versión 0.2.1)

- **PyInstaller.** Del equipo de PyInstaller. GPL 2 o posterior con excepción para el bootloader.
  https://pyinstaller.org
- **Inno Setup.** Copyright (C) 1997-2026 Jordan Russell y Martijn Laan. Licencia propia de Inno Setup.
  https://jrsoftware.org/isinfo.php — El instalador para Windows está hecho con Inno Setup.
- **Ed25519 (RFC 8032).** Algoritmo de Daniel J. Bernstein y colaboradores; RFC de Simon Josefsson e
  Ilari Liusvaara. Nuestra implementación en Python puro (asistente/ed25519.py) es GPL 2 o posterior.
- **En la versión para Debian:** python-xlib (LGPL 2.1 o posterior), srt de Chris Down (MIT) y
  speech-dispatcher, del proyecto Brailcom y colaboradores (GPL 2 o posterior).
- **En la carpeta para pendrive de Linux (desde 0.2.2):** el instalador habla con spd-say
  (speech-dispatcher) o con eSpeak NG (GPL 3 o posterior), y pide la contraseña con pkexec, de
  polkit (LGPL 2 o posterior). Para leer lo marcado usa xclip (GPL 2 o posterior) o xsel (tipo MIT).
- **Voz de Windows (SAPI 5) y Narrador.** De Microsoft, parte de Windows: el instalador los usa,
  no los incluye.
- **JAWS.** De Freedom Scientific (Vispero): si está funcionando, el instalador habla por él con
  su interfaz para programas. No se incluye.

## Ícono (desde la versión 0.2.5)

- **La letra K** (carpeta iconos). Desde 0.2.8, el ícono principal es una K blanca gruesa sobre un
  cuadrado morado oscuro con borde claro, para baja visión. Dibujada por el proyecto con figuras geométricas, con el programa
  herramientas\crear_iconos.py (sin fuentes tipográficas). Licencia **CC0 1.0** (dominio público); ver
  iconos\LICENCIA.txt.

## Diccionario del autocorrector (desde la versión 0.2.8)

- **Diccionario de español de Hunspell, variante de Chile** (proyecto RLA-ES, el que usa LibreOffice).
  Autor principal: Santiago Bosio, con los colaboradores del proyecto RLA-ES. Triple licencia
  GPL 3+, LGPL 3+ o MPL 1.1+; Kuruf lo usa bajo LGPL 3 o posterior. Archivos originales en
  herramientasuentes-diccionario; licencia en licencias\diccionario-espanol-RLA-ES.txt.

## Sonidos

- **Chasquidos de dedos provisorios** (sonidos/chasquidos). Generados por el proyecto con Python. GPL 2 o posterior. Se reemplazarán por grabaciones de Punky; su licencia y crédito se anotarán aquí.
- **Pitidos suaves y claros.** Generados por el proyecto con fórmulas matemáticas. GPL 2 o posterior.
- **Sonidos identificables** (sonidos/identificables, desde 0.2.8). Un sonido distinto para cada aviso, generados por el proyecto con Python. **CC0 1.0** (dominio público). Ver sonidos.md.
- **Canto provisorio** (sonidos/canto, desde 0.2.3). Dos melodías originales generadas por el proyecto. GPL 2 o posterior. Se reemplazarán más adelante.

## Textos de entretención (desde la versión 0.2.3)

Los chistes (chistes.ini), el manifiesto (manifiesto.txt) y las recetas (recetas.ini) los escribió el proyecto. Son **provisorios** y GPL 2 o posterior. No se copió ningún chiste, letra ni grabación de nadie.

## Voces

Kuruf no incluye voces: habla por el lector de pantalla (NVDA u Orca) o por las voces ya instaladas en el sistema, como SAPI 5, Windows OneCore o speech-dispatcher con eSpeak NG. Las voces de propietario solo se usan si la persona las tiene instaladas con su propia licencia. Si más adelante se incluye Piper, aquí se anotarán Piper y cada voz incluida, solo con licencias libres.
