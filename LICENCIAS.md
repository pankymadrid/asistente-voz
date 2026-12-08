# Licencias de Kuruf, el asistente de voz

> **Esto no es asesoría legal; revisar con alguien experto antes de publicar.**

Fecha de revisión: 6 de diciembre de 2026.
Revisé los archivos de licencia reales de cada pieza. Cuando no venían en el equipo, revisé la página oficial.

---

## 1. Licencia de cada pieza

### Piezas que ya usamos

| Pieza | Versión | Licencia | Dónde lo verifiqué |
|---|---|---|---|
| Python | 3.12.10 | PSF License | Licencia de Python, incluida en la instalación |
| Vosk (librería) | 0.3.45 | Apache 2.0 | Metadatos del paquete y archivo COPYING de github.com/alphacep/vosk-api |
| Modelo vosk-model-small-es-0.42 | 0.42 | Apache 2.0 | Tabla de modelos de alphacephei.com/vosk/models. El README del modelo solo dice "Copyright 2022-2050 AC Technologies LLC" |
| libvosk.dll (dentro de Vosk) | — | Apache 2.0. Incluye Kaldi y OpenFST, ambos Apache 2.0 | Paquete vosk |
| libgcc_s_seh-1.dll, libstdc++-6.dll y libwinpthread-1.dll (dentro de Vosk) | — | GPL 3 con la "excepción de biblioteca de ejecución de GCC" (GCC Runtime Library Exception). La excepción permite distribuirlas con cualquier programa. libwinpthread es de MinGW-w64, con licencia tipo MIT/BSD | Paquete vosk |
| nvdaControllerClient.dll | 2026.3.2 | LGPL 2.1 | lib\nvdaControllerClient-licencia.txt y readme.md del paquete oficial |
| sounddevice | 0.5.6 | MIT | Archivo LICENSE del paquete |
| PortAudio (dentro de sounddevice) | — | MIT | README de portaudio-binaries |
| ASIO SDK de Steinberg (solo en los archivos *-asio.dll de sounddevice) | — | Licencia propia de Steinberg | README de portaudio-binaries. **No los necesitamos: no incluirlos al empaquetar** |
| pywin32 | 312 | PSF License según el paquete; sus archivos License.txt son tipo BSD (Mark Hammond) | Metadatos y archivos License.txt del paquete |
| cffi | 2.1.1 | MIT-0 | LICENSE del paquete |
| pycparser | 3.12 | BSD-3-Clause | LICENSE del paquete |
| requests | 2.34.2 | Apache 2.0, con un archivo NOTICE | LICENSE y NOTICE del paquete |
| urllib3 | 2.8.0 | MIT | LICENSE del paquete |
| idna | 3.21 | BSD-3-Clause | LICENSE del paquete |
| charset-normalizer | 3.5.3 | MIT | LICENSE del paquete |
| certifi | 2026.11.20 | MPL 2.0 | LICENSE del paquete |
| tqdm | 4.70.1 | MPL 2.0 y MIT | LICENCE del paquete |
| srt | 3.5.3 | MIT | LICENSE del paquete |
| websockets | 17.4 | BSD-3-Clause | LICENSE del paquete |
| colorama | 0.4.6 | BSD | LICENSE del paquete |
| numpy | 2.5.5 | BSD-3-Clause, 0BSD, MIT, Zlib y CC0 (llegó con wxPython) | LICENSE.txt del paquete |
| pip | 26.3 | MIT | Solo es una herramienta de instalación, no se distribuye con el asistente |

Nota: requests, urllib3, idna, charset-normalizer, certifi, tqdm, srt y websockets llegaron como dependencias de Vosk, porque Vosk sirve también para descargar modelos y transcribir. Varias de ellas quizás no se necesiten en el programa final.

### Nuevo en la versión 0.2.1: herramientas para armar el instalador y el paquete

Revisado el 6 de diciembre de 2026.

| Pieza | Versión | Licencia | ¿Va dentro de lo que se distribuye? | Dónde lo verifiqué |
|---|---|---|---|---|
| PyInstaller | 6.22.3 | GPL 2 o posterior, **con una excepción para el "bootloader"**: el pequeño programa de arranque que queda dentro de Kuruf.exe se puede distribuir con cualquier programa, con cualquier licencia | Sí, el bootloader va dentro de los .exe | licenses\COPYING.txt del paquete, copiado en licencias\PyInstaller-GPL-2.0-con-excepcion.txt |
| pyinstaller-hooks-contrib | 2026.10 | GPL 2 o posterior y Apache 2.0 | No: solo se usa para armar | Metadatos del paquete |
| altgraph, pefile, packaging, setuptools, pywin32-ctypes | — | MIT, BSD y Apache 2.0 | No: llegaron con PyInstaller y solo se usan para armar | Metadatos de los paquetes |
| Inno Setup | 7.1.1 | Licencia propia de Inno Setup (Jordan Russell y Martijn Laan), de tipo BSD: permite cualquier uso, incluso comercial, si se mantienen los avisos de copyright | Sí, el programa de instalación y el desinstalador están hechos con Inno Setup | https://jrsoftware.org/files/is/license.txt, copiado en licencias\InnoSetup-licencia.txt |
| Ed25519 (firma de los códigos) | — | Código propio del proyecto, GPL 2 o posterior, escrito a partir del RFC 8032 | Sí | asistente\ed25519.py |

**Atención con Inno Setup:** la licencia permite el uso comercial gratis, pero la página oficial *pide* (no obliga) que "todos los usuarios comerciales" compren una licencia comercial (https://jrsoftware.org/isorder.php). Mientras el proyecto sea gratuito y viva de donaciones, no corresponde. Si más adelante el plan empresarial genera ingresos, conviene comprar una o donar a Inno Setup.

### Nuevo en la versión 0.2.1: paquete para Debian

Dentro del .deb, en /opt/kuruf/vendor, van tres piezas que Debian no trae:

| Pieza | Versión | Licencia |
|---|---|---|
| vosk para Linux x86_64 (con libvosk.so) | 0.3.45 | Apache 2.0 |
| sounddevice (versión universal, sin PortAudio dentro) | 0.5.6 | MIT |
| srt (un solo archivo) | 3.5.3 | MIT |

El paquete pide a Debian estas piezas, que no van dentro del .deb: python3-wxgtk4.0 (wxWindows Library Licence), python3-numpy (BSD), python3-cffi (MIT), python3-requests (Apache 2.0), python3-tqdm (MPL 2.0 y MIT), python3-xlib (LGPL 2.1 o posterior), libportaudio2 (MIT), speech-dispatcher (GPL 2 o posterior y LGPL), pkexec (LGPL 2 o posterior), xdg-user-dirs y xdg-utils (GPL y MIT), pulseaudio-utils o alsa-utils (LGPL y GPL). Recomienda Orca (LGPL 2.1 o posterior). Todas son compatibles con la GPL 3.

### Nuevo en la versión 0.2.2: NVDA dentro del instalador y lectura en Linux

Revisado el 6 de diciembre de 2026.

| Pieza | Versión | Licencia | ¿Va dentro de lo que se distribuye? | Dónde lo verifiqué |
|---|---|---|---|---|
| NVDA (instalador oficial nvda_2026.3.2.exe, sin cambios) | 2026.3.2 | GPL 2 o posterior, con dos excepciones (complementos y archivos de Microsoft). Trae dentro piezas GPL 3, LGPL 3, BSD, MIT y Apache | Sí, dentro del instalador de Windows, que lo ofrece solo si no hay lector de pantalla. No se instala solo: la persona lo elige | copying.txt de NVDA (etiqueta release-2026.3.2 en github.com/nvaccess/nvda), copiado en licencias\NVDA-licencia-GPL-2-o-posterior.txt. Firma digital de NV Access Limited válida y SHA-1 igual al publicado por api.nvaccess.org |
| nvdaControllerClient.dll de 32 bits | 2026.3.2 | LGPL 2.1 | Sí, dentro del instalador (el instalador es de 32 bits), para hablar por NVDA | license.txt de nvda_2026.3.2_controllerClient.zip |
| xclip o xsel (Debian) | — | xclip: GPL 2 o posterior. xsel: tipo MIT | No: el paquete .deb solo los recomienda | Paquetes de Debian |
| espeak-ng (Debian, si no hay spd-say) | — | GPL 3 o posterior | No: el instalador del pendrive lo usa si ya está | Paquete de Debian |

**Obligaciones por incluir NVDA:** como se distribuye un programa GPL ya compilado, hay que dar acceso a su código fuente. Se cumple indicando dónde está: github.com/nvaccess/nvda, etiqueta release-2026.3.2, y ofreciendo entregar una copia si alguien la pide (anotado en licencias\LEEME.md). Además va su licencia completa, el instalador va sin cambios y no se usa la marca NVDA en el nombre del asistente.

### Nuevo en la versión 0.2.3: fechas, diccionario, canto y entretención

Revisado el 7 de diciembre de 2026, con los metadatos de los paquetes instalados en .venv.

| Pieza | Versión | Licencia | ¿Va dentro de lo que se distribuye? |
|---|---|---|---|
| dateparser | 1.5.1 | BSD-3-Clause | Sí (en Windows dentro del .exe; en Debian se pide python3-dateparser) |
| python-dateutil | 4.0.0 | Apache 2.0 y BSD-3-Clause | Sí, dependencia de dateparser |
| pytz | 2026.6 | MIT | Sí, dependencia de dateparser |
| regex | 2026.12.6 | Apache 2.0 (y CNRI-Python en partes antiguas) | Sí, dependencia de dateparser |
| tzlocal | 5.4.5 | MIT | Sí, dependencia de dateparser |
| tzdata | 2026.6 | Apache 2.0 (datos de zonas horarias de IANA, dominio público) | Sí, dependencia de dateparser |
| Wikcionario en español (es.wiktionary.org) | — | Textos CC BY-SA 4.0 (y GFDL) | No se incluye: el asistente consulta en internet. Si se arma el diccionario sin internet, el archivo queda solo en el equipo de la persona. Siempre se dice "Fuente: Wikcionario" |
| Chistes, manifiesto, recetas y melodías del canto | — | Escritos y generados por el proyecto: GPL 2 o posterior. Son **provisorios** | Sí |

Notas:

- **CC BY-SA del Wikcionario:** pide dar crédito y compartir igual. Al leer una definición el asistente dice la fuente. Si algún día se distribuye el diccionario sin internet ya armado, hay que distribuirlo con licencia CC BY-SA y el crédito; por ahora no se distribuye: cada persona lo descarga desde su equipo.
- **Chistes, letras y grabaciones:** no se copió ningún chiste, letra ni grabación de nadie. Los dos audios del canto (sonidos/canto/canto-3.wav y canto-4.wav) son melodías originales generadas con fórmulas.
- **Calendarios e inteligencias artificiales:** solo se preparó la ventana; no se usa ninguna biblioteca ni API de Google, Microsoft, Apple, DeepSeek, Hugging Face u otros. Al conectarlos habrá que revisar sus condiciones de uso.

### Nuevo en la versión 0.2.4: inglés y versión portable

Revisado el 7 de diciembre de 2026.

| Pieza | Versión | Licencia | ¿Va dentro de lo que se distribuye? |
|---|---|---|---|
| Modelo vosk-model-small-en-us-0.15 (reconocimiento de voz en inglés) | 0.15 | Apache 2.0 (tabla de modelos de alphacephei.com/vosk/models) | Sí, en la carpeta modelos (unos 40 MB comprimido, 68 MB descomprimido). Descargado de https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip; SHA-256 del zip: 30F26242C4EB449F948E42CB302DD7A686CB29A3423A8367F99FF41780942498. El zip se revisó (sin archivos dañados) y el modelo carga bien |
| Instalador de NVDA 2026.3.2 en la versión portable | 2026.3.2 | GPL 2 o posterior | Sí, sin cambios, en la carpeta NVDA del pendrive, junto con su licencia (licencia-NVDA.txt). Igual que en el instalador, se ofrece tal cual lo publica NV Access |
| Textos en inglés (textos_en.ini y ordenes_en.ini) | — | Escritos por el proyecto: GPL 2 o posterior | Sí |
| Mensajes en inglés de Inno Setup (Default.isl) | 7 | Licencia de Inno Setup (ver licencias\InnoSetup-licencia.txt) | Sí, dentro del instalador |

Notas:

- **Apache 2.0 del modelo en inglés:** permite distribuirlo, también con fines comerciales, con la licencia (licencias\Apache-2.0.txt) y el crédito a Alpha Cephei. Ya están.
- **NVDA en el pendrive:** al distribuir NVDA hay que dar acceso a su código fuente (GPL). Como no se cambia, basta con indicar dónde está: https://github.com/nvaccess/nvda (también lo dice licencia-NVDA.txt).

### Nuevo en la versión 0.2.5: nombre Kuruf, ícono y Visual C++

Revisado el 7 de diciembre de 2026.

| Pieza | Licencia | ¿Va dentro de lo que se distribuye? | Notas |
|---|---|---|---|
| Ícono de la letra K (carpeta iconos) | **CC0 1.0** (dominio público) | Sí: en Kuruf.exe, el instalador, los accesos directos, la bandeja y el .deb | Dibujado por el proyecto con herramientas\crear_iconos.py, con figuras geométricas, sin fuentes tipográficas. Ver iconos\LICENCIA.txt |
| herramientas\crear_iconos.py | GPL 2 o posterior | No: solo arma los íconos | Usa solo numpy y la biblioteca estándar de Python. No se usó Pillow |
| Bibliotecas de ejecución de Visual C++ (vcruntime140.dll, vcruntime140_1.dll, msvcp140.dll) | Licencia de Microsoft Visual Studio: son "código distribuible" (Distributable Code), que se puede incluir con un programa | Sí, ya venían dentro del programa (las copia PyInstaller desde Python, wxPython y numpy) | **No hace falta instalar el "Microsoft Visual C++ Redistributable"** en un equipo limpio: se revisaron todas las DLL que pide el programa armado. La única que faltaba era mfc140u.dll, que solo pedía win32ui.pyd (pywin32), que Kuruf no usa; desde 0.2.5 se deja fuera del programa |

**El nombre Kuruf** viene del mapudungun ("kürüf", viento). No es una marca registrada de nadie que conozcamos,
pero es un nombre provisorio: se consultará con organizaciones mapuche antes de usarlo como definitivo (ver
CREDITOS.md). El repositorio de GitHub sigue llamándose asistente-voz por ahora.

### Nuevo en la versión 0.2.6: Wikipedia y conexiones a internet

Revisado el 8 de diciembre de 2026. **No se agregó ninguna biblioteca nueva**: todo usa Python, pywin32 y ctypes.
Los datos se consultan en internet y no se distribuyen dentro del programa.

| Fuente | Licencia o condiciones | Cómo se cumple |
|---|---|---|
| Wikipedia en español (es.wikipedia.org), API REST y API de MediaWiki | Textos **CC BY-SA 4.0** (y GFDL) | Kuruf dice "Según Wikipedia" antes de leer y ofrece abrir el artículo. No guarda ni distribuye los textos. Si algún día se guardan artículos para usar sin internet, deben ir con CC BY-SA y el crédito |
| Open-Meteo (clima, ubicación y calidad del aire) | Datos **CC BY 4.0**; la API gratuita es para uso no comercial | Kuruf dice "Datos de Open-Meteo". Si el proyecto llega a cobrar, revisar el plan comercial de Open-Meteo |
| mindicador.cl (dólar, euro, UF, UTM) | Servicio gratuito; los datos vienen del Banco Central de Chile | Kuruf dice "Fuente: mindicador.cl" |
| radio-browser.info (radios) | Datos de dominio público (la base de datos es libre) | Solo se usa la dirección de la radio; el audio lo abre el reproductor del equipo |
| MINSAL, farmacias de turno (midas.minsal.cl) | Datos públicos del Ministerio de Salud de Chile | Kuruf dice "Fuente: Ministerio de Salud" |
| Noticias y podcasts por RSS | Cada medio tiene sus condiciones | Solo se leen títulos de la dirección que la persona elige; no viene ninguna de fábrica |
| IPolicyConfig (cambiar la salida de sonido) | Interfaz interna, no documentada, de Windows | No es una pieza de código de terceros: se llama a Windows. Puede dejar de funcionar en una versión futura de Windows |

Todas las conexiones vienen **apagadas**: solo se consultan si la persona las activa en la configuración avanzada.
Google, DuckDuckGo, Bing y YouTube no se consultan desde Kuruf: solo se abre el navegador con la búsqueda.

### Nuevo en la versión 0.2.8: autocorrector, sonidos identificables y actualizaciones

Revisado el 8 de diciembre de 2026. **No se agregó ninguna biblioteca nueva de Python.**

| Pieza | Autor | Licencia | Cómo se cumple |
|---|---|---|---|
| Diccionario de español para Hunspell, variante de Chile (es_CL.aff y es_CL.dic), del proyecto RLA-ES, el mismo que usa LibreOffice | Santiago Bosio y colaboradores del proyecto RLA-ES | **Triple licencia: GPL 3 o posterior, LGPL 3 o posterior, o MPL 1.1 o posterior** (se puede elegir cualquiera) | Se usa bajo **LGPL 3 o posterior**, compatible con nuestra GPL. Los archivos originales están en herramientas/fuentes-diccionario (con su LICENSE.md y su README). La lista de palabras expandida (diccionarios/palabras_es.txt.gz) y sus huellas (palabras_es.huellas.npy) son una obra derivada y siguen bajo la misma licencia; el texto va en licencias/diccionario-espanol-RLA-ES.txt. Se distribuyen junto con sus fuentes, así que cualquiera puede rehacerlas con herramientas/crear_diccionario.py |
| Sonidos identificables (sonidos/identificables) | Generados por el proyecto con Python (asistente/sonidos.py) | **CC0 1.0** (dominio público) | No usan grabaciones de nadie: son tonos, soplidos y clics calculados con fórmulas |
| Firma Ed25519 de las actualizaciones (asistente/ed25519.py) | Escrita por el proyecto, siguiendo el RFC 8032 | GPL 2 o posterior (nuestra) | La clave privada no se publica (carpeta claves-privadas, fuera de git) y es distinta de la clave de las donaciones |
| API de GitHub Releases (api.github.com) | GitHub | Condiciones de uso de GitHub | Solo se consulta si la persona lo pide o activa la revisión mensual. No se envía ningún dato personal |

### Piezas que podríamos usar o reutilizar

| Pieza | Licencia | Detalle |
|---|---|---|
| NVDA | GPL 2 o posterior, con dos excepciones | Archivo copying.txt. **Excepción 1:** los complementos y controladores se consideran obra derivada de NVDA y deben tener licencia GPL 2 o posterior. Pueden usar piezas con otras licencias si esas piezas no impiden la licencia GPL 2 o posterior y no se conectan con NVDA fuera del complemento. **Excepción 2:** archivos de Microsoft (msvc*.dll, mfc*.dll) |
| Piezas dentro de NVDA | eSpeak: GPL 3. LibLouis: LGPL 3. BrlAPI: LGPL 3. Las librerías Python que NVDA incluye son BSD, MIT, Python, LGPL 3 o posterior y Apache | Archivo copying.txt de NVDA. Dato importante: NVDA ya combina código GPL 2 o posterior con piezas GPL 3 y Apache. O sea, en la práctica NVDA se distribuye bajo los términos de GPL 3 |
| Orca | LGPL 2.1 o posterior | Archivo COPYING y encabezados de los archivos, como "version 2.1 of the License, or (at your option) any later version" |
| wxPython | wxWindows Library Licence 3.1 | Es la LGPL con una excepción: permite distribuir la versión compilada bajo los términos propios del autor (página oficial wxpython.org/pages/license) |

---

## 2. Qué licencia debería tener nuestro asistente

### Lo que hay que resolver

- **Código de NVDA:** GPL 2 o posterior. Para usarlo, nuestro código debe ser GPL 2 o GPL 3; no puede ser una licencia más permisiva.
- **Código de Orca:** LGPL 2.1 o posterior. La LGPL permite pasarlo a GPL 2 o GPL 3 sin problema.
- **Vosk:** Apache 2.0. **No es compatible con GPL 2 "solo"**, pero **sí con GPL 3**.
- **Complemento de NVDA:** NVDA exige que tenga licencia GPL 2 o posterior. Si lo hiciéramos "GPL 3 o posterior", no cumpliríamos esa regla.

### Recomendación: **GPL 2 o posterior** ("GPL-2.0-or-later") para nuestro código

Es la misma licencia de NVDA. Funciona así:

1. Cada archivo de nuestro código dice "GPL 2 o posterior". Así cumple la regla de NVDA para el complemento y podemos copiar código de NVDA.
2. El código de Orca, que es LGPL 2.1 o posterior, se puede incluir bajo GPL 2 o posterior.
3. El programa completo, distribuido junto con Vosk (Apache 2.0) y las librerías GCC (GPL 3 con excepción), se usa bajo los términos de **GPL 3**. El "o posterior" lo permite. Es lo mismo que hace NVDA con eSpeak y sus librerías Apache.
4. Para no complicar el complemento de NVDA, este debe ser pequeño y **no incluir Vosk**. Vosk vive en el programa independiente, y el complemento solo se comunica con él. Así el complemento queda puro GPL 2 o posterior.

**Alternativa más simple:** "GPL 3 o posterior" para todo. Es más clara con Apache 2.0, y también permite usar código de NVDA y de Orca. **Pero** el complemento de NVDA tendría que tener aparte la licencia GPL 2 o posterior. Por eso recomiendo GPL 2 o posterior desde el principio.

**No recomiendo** MIT ni Apache para nuestro código: no permitirían copiar código de NVDA.

---

## 3. Obligaciones al publicarlo

1. **Código fuente disponible.**
   - Quien reciba el programa debe poder conseguir el código fuente completo, junto con los scripts para armarlo.
   - Lo más simple es publicarlo en un repositorio público, como GitHub, GitLab o Codeberg, y poner el enlace en el programa y en la página de descarga.
   - Si se distribuye en la distribución de Linux, el paquete fuente también debe estar disponible.
2. **Texto de las licencias.**
   - Incluir el archivo COPYING con el texto de GPL 2 y GPL 3.
   - Incluir el texto de cada licencia de terceros: Apache 2.0, LGPL 2.1, MIT, BSD, MPL 2.0, PSF y wxWindows. Pueden ir en una carpeta `licencias/`.
3. **Avisos de copyright.**
   - Cada archivo nuestro lleva un encabezado corto: año, autor, "GPL 2 o posterior" y "sin garantía".
   - Hay que mantener intactos los avisos de copyright de los archivos copiados de NVDA, Orca u otros.
4. **Marcar los cambios.** Si se modifica código de otros, hay que anotar en el archivo que fue modificado y cuándo. GPL y Apache lo piden.
5. **Archivos NOTICE de Apache.** Si una pieza Apache trae un archivo NOTICE, como requests, hay que incluirlo.
6. **nvdaControllerClient.dll (LGPL 2.1).**
   - Distribuirla sin modificar, con su licencia.
   - Indicar dónde se consigue su código: el repositorio de NVDA.
   - Permitir que la persona la reemplace por otra versión. Al ser un archivo aparte, esto ya se cumple.
7. **Sin garantía.** Hay que decir claramente que el programa se entrega "sin garantía".
8. **Marcas.** Las licencias de software no dan permiso para usar marcas. No conviene llamar al programa "NVDA algo" ni "Orca algo", ni usar sus logos. Sí se puede decir "funciona con NVDA y Orca".
9. **ASIO.** No incluir los archivos *-asio.dll de sounddevice, porque tienen otra licencia y no los necesitamos. Desde la versión 0.2.1 la receta de PyInstaller los saca sola y construir_windows.py revisa que no queden.
12. **Instalador y paquete (desde 0.2.1).**
    - El instalador muestra la licencia GPL y la deja instalada (COPYING), junto con la carpeta licencias.
    - Hay que mantener el aviso de copyright de Inno Setup.
    - El código fuente, incluidos los guiones de armado de la carpeta empaquetar, debe estar disponible donde se publique el instalador. La dirección va en proyecto.ini (codigo_fuente).
    - La clave privada de los códigos de agradecimiento no es código fuente: no se publica.
    - Desde 0.2.2 el instalador de Windows lleva NVDA sin cambios. Su código fuente está en github.com/nvaccess/nvda (etiqueta release-2026.3.2). Si alguien pide una copia, hay que entregarla.
10. **Voces.**
    - El asistente no incluye ni vende voces de propietario. Solo usa las voces ya instaladas en el sistema, como SAPI 5, Windows OneCore o speech-dispatcher, o las que la persona compró con su propia licencia, si esa licencia permite usarlas en otros programas.
    - Si más adelante se incluye Piper (GPL 3 o posterior, compatible con nuestra GPL 2 o posterior), cada voz tiene su propia licencia. Muchas son solo de uso no comercial, como la española "Sharvard". Solo se pueden incluir voces con licencia libre, anotadas en CREDITOS.md.
11. **Sonidos.**
    - Los chasquidos y pitidos actuales los generó el proyecto: son GPL 2 o posterior.
    - Si se reemplazan por grabaciones, deben ser propias o CC0, o tener otra licencia libre compatible, con su crédito en CREDITOS.md.

---

## 4. ¿Se pueden pedir donaciones y cobrar?

- **Donaciones: sí,** sin ningún problema. NV Access, los creadores de NVDA, vive de donaciones.
- **Cobrar por el programa: sí, la GPL lo permite.** Se puede cobrar por cada copia, por ejemplo por la descarga o por un USB con el programa.
  - Pero hay que entregar el código fuente, y quien lo compra puede regalarlo o venderlo a su vez.
  - En la práctica, casi nadie paga por algo que se puede bajar gratis, así que este modelo funciona poco.
- **Cobrar por servicios: sí, y es lo más común:**
  - instalación y configuración;
  - capacitación y cursos;
  - soporte técnico;
  - adaptaciones a pedido;
  - equipos con la distribución de Linux accesible ya instalada.
- **Servicios de IA:** si más adelante el asistente usa IA en internet, se puede ofrecer un plan pagado que incluya el costo de esas consultas. Lo que se cobra es el servicio, no el programa.
- **Lo que no se puede hacer:** cerrar el código, prohibir que otros lo compartan, o agregar condiciones que la GPL no permite.

---

## 5. Créditos

El asistente usa o se inspira en estos proyectos libres. Gracias a sus autores.

- **NVDA (NonVisual Desktop Access).** De NV Access Limited y colaboradores. GPL 2 o posterior. https://www.nvaccess.org — https://github.com/nvaccess/nvda
  - Usamos nvdaControllerClient (LGPL 2.1) para hablar por NVDA.
  - Tomamos como referencia sus comandos, su configuración y su inicio automático.
- **Orca.** Proyecto GNOME; copyright de Sun Microsystems, Igalia S.L. y colaboradores. LGPL 2.1 o posterior. https://orca.gnome.org — https://gitlab.gnome.org/GNOME/orca
  - Tomamos como referencia sus comandos, su control remoto por D-Bus y sus extensiones.
- **Vosk y los modelos pequeños en español y en inglés (desde 0.2.4).** De Alpha Cephei y AC Technologies LLC. Apache 2.0. https://alphacephei.com/vosk
  - Incluye Kaldi y OpenFST, ambos Apache 2.0.
- **PortAudio.** De Ross Bencina, Phil Burk y colaboradores. MIT.
- **sounddevice.** De Matthias Geier. MIT.
- **pywin32.** De Mark Hammond y colaboradores. PSF y licencias tipo BSD.
- **wxPython**, si se usa en la versión 0.2. De Robin Dunn y el equipo de wxPython; wxWidgets de Julian Smart y su equipo. wxWindows Library Licence.
- **Python.** De la Python Software Foundation. PSF.
- **requests, urllib3, idna, charset-normalizer, certifi, tqdm, srt, websockets, cffi, pycparser y colorama.** De sus respectivos autores, con las licencias de la tabla 1.
