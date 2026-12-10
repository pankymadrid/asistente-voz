# Arquitectura de Kuruf, el asistente de voz (versión 0.2.5)

La versión 0.2 es el **núcleo independiente** del camino 4 (híbrido) de informe-referencias.md.
La 0.2.1 le suma el instalador, el primer inicio, el permiso con contraseña, las donaciones,
el paquete para Debian y los pendientes de version-0.2.md (ver "Novedades de la versión 0.2.1").
La 0.2.2 hace que el instalador hable desde el inicio, ofrece NVDA o el Narrador si no hay lector de pantalla,
agrega la carpeta para pendrive de Linux y la lectura propia del asistente (ver "Novedades de la versión 0.2.2").
La 0.2.3 suma atajos con Control derecho, consola para escribir órdenes, fechas, agenda, calculadora,
saludo y despedidas, entretención, diccionario y ventanas preparadas para IA y calendarios
(ver "Novedades de la versión 0.2.3"; manda version-0.2.3.md).
La 0.2.4 suma el inglés (instalador, ventanas, tutorial y reconocimiento de voz), el botón Desinstalar en la
configuración, el tutorial al iniciar y la versión portable para pendrive (ver "Novedades de la versión 0.2.4";
manda version-0.2.4.md).
La 0.2.5 le da el nombre provisorio **Kuruf** (del mapudungun "kürüf", viento), el ícono de la letra K, la
copia de los datos desde la carpeta vieja y la orden "cómo te llamas" (ver "Novedades de la versión 0.2.5";
manda version-0.2.5.md). El paquete de Python sigue llamándose `asistente`.
El complemento pequeño de NVDA queda para la versión 0.3.
Lo que manda sobre el comportamiento es version-0.2.md, más instalador-y-primer-inicio.md.

## Cómo se usa

- **Para hablar:** doble toque en Control derecho, manteniéndolo apretado en el segundo toque.
  - Suena un chasquido y escucha mientras la tecla esté apretada.
  - Al soltarla, el asistente entiende la orden y avisa el resultado (ver "Sonidos").
  - Como NVDA se calla al apretar Control, el micrófono no escucha a NVDA.
- **Un toque** en Control derecho calla al asistente.
- **Cuando el asistente pregunta algo:**
  - Control derecho + Enter dice que sí.
  - Control derecho + Escape cancela.
  - Para reintentar, vuelve a hablar con el doble toque: lo nuevo reemplaza la pregunta.
- **Para cerrar:** Control derecho + Shift + Q, o decir "salir".
- **Otra tecla:** en la configuración se puede elegir Control izquierdo y la velocidad del doble toque.

Las teclas Enter y Escape solo se bloquean mientras el asistente está esperando una respuesta. El resto del tiempo funcionan normal en todos los programas.

## Archivos

```
proyecto-asistente/
  iniciar.pyw              arranca sin consola (lo usa el inicio automático)
  iniciar-asistente.bat    lo mismo, con doble clic
  iniciar-modo-texto.bat   modo texto: se escriben las órdenes (para probar)
  ordenes.ini              frases de cada orden, nombres propios y carpetas personales
  ordenes_en.ini           lo mismo en inglés (0.2.4)
  textos_es.ini            textos de las ventanas y frases habladas en español (0.2.4; Bloc de notas)
  textos_en.ini            lo mismo en inglés (0.2.4)
  portable.ini             solo en la versión portable: los datos van en la carpeta "datos" (0.2.4)
  asistente/
    principal.py           arranque, registro (asistente.log) y una sola copia abierta a la vez
    bandeja.py             ícono en el área de notificación, une teclado y ventana
    nucleo.py              cola de eventos: une escuchar, entender, actuar y hablar
    teclado.py             gancho de teclado de Windows y lógica del doble toque
    escuchar.py            micrófono y Vosk
    entender.py            busca la orden en ordenes.ini y sugiere la más parecida
    actuar.py              hace cada orden
    voz.py                 motores de voz: lector de pantalla (NVDA, Orca) y voz del sistema
    sonidos.py             sonidos de aviso: chasquidos y pitidos
    conexion.py            saber si hay internet y revisar Wi-Fi, cable y modo avión
    configuracion.py       config.ini con valores por defecto declarados
    ventana_config.py      ventana de configuración (wxPython)
    inicio_automatico.py   clave Run del usuario (Windows) o autostart (Linux)
    ventanas_extra.py      primer inicio y perfil, donaciones, registro voluntario
    donaciones.py          cuándo pedir o agradecer, y códigos de agradecimiento
    ed25519.py             firma digital Ed25519 en Python puro (revisa los códigos)
    permiso_sistema.py     confirmar con la contraseña del equipo (Windows y Linux)
    microfono.py           punto de nivel, "Te escucho bien", Probar y tono
    colores.py             colores de las ventanas: sistema, normal, oscuro, alto contraste
    teclado_linux.py       tecla para hablar en Linux, con X11 (sin probar)
    lectura.py             leer título, selección, lo copiado y dónde estoy (Windows y Linux)
    lectores.py            saber si hay lector de pantalla; en Linux, activar Orca
    atajos.py              atajos con Control derecho y lectura de la tecla de NVDA (0.2.3)
    ventanas_herramientas.py  consola, ¿Seguro?, ayuda y contacto, atajos, IA, calendario, diccionario (0.2.3)
    numeros.py             números dichos con palabras a cifras, y cifras a texto (0.2.3)
    calculadora.py         cuentas dichas en voz (0.2.3)
    fechas.py              fechas en lenguaje general y feriados de Chile (0.2.3)
    agenda.py              agenda propia, avisos e importar/exportar .ics (0.2.3)
    calendarios.py         Google, Outlook, iCloud, CalDAV: preparado, sin conectar (0.2.3)
    entretencion.py        saludo, despedidas, chistes, recetas, manifiesto y canto (0.2.3)
    diccionario.py         "qué significa": Wikcionario por internet o diccionario local (0.2.3)
    diccionario_local.py   arma el diccionario sin internet desde el volcado del Wikcionario (0.2.3)
    credenciales.py        claves cifradas: Administrador de credenciales o secret-tool (0.2.3)
    proveedores_ia.py      lista de servicios de IA (preparada, sin conectar) (0.2.3)
    textos.py              textos en español e inglés, leídos de textos_es.ini y textos_en.ini (0.2.4)
    tutorial.py            texto del tutorial con los atajos configurados (0.2.4)
    icono_tema.py          qué K mostrar en la bandeja según el tema de Windows (0.2.5)
  chistes.ini              chistes provisorios (se editan con el Bloc de notas)
  recetas.ini              recetas chilenas
  manifiesto.txt           manifiesto provisorio
  sonidos/canto/           audios provisorios de "canta una canción"
  proyecto.ini             único lugar con las direcciones web (donaciones, plan empresarial)
  PRIVACIDAD.md            política de privacidad
  PERMISOS.txt             lo que puede hacer el asistente (se muestra en el instalador)
  sonidos/chasquidos/      chasquido-1, -2 y -3.wav (provisorios; se pueden reemplazar por grabaciones)
  pruebas/                 pruebas automáticas
  iconos/                  la letra K: PNG originales, kuruf.ico y los de la bandeja; CC0 (0.2.5)
  licencias/               licencias de terceros
  empaquetar/              instalador de Windows y paquete .deb
    asistente.spec         receta de PyInstaller
    instalador.iss         guion de Inno Setup
    construir_windows.py   arma el programa y compila el instalador
    construir_deb.py       arma el paquete .deb (en Python puro)
    modo_texto.py          arranque de Kuruf-texto.exe
    asistente.ico          ícono viejo (círculo azul con A); desde 0.2.5 se usa iconos\kuruf.ico
  herramientas/            solo para Punky
    codigos_agradecimiento.py  crea códigos de agradecimiento firmados
    crear-codigo.bat       lo mismo, con doble clic
    crear_iconos.py        dibuja la K y escribe los PNG y los .ico, solo con numpy (0.2.5)
  claves-privadas/         clave privada para firmar (NO va en git ni en el instalador)
```

La configuración, el registro y los pitidos se guardan en la carpeta de datos del usuario: `%APPDATA%\Kuruf`
(hasta la 0.2.4, `%APPDATA%\AsistenteVoz`; en Linux `~/.config/kuruf`, antes `~/.config/asistente-voz`).
En la versión portable (0.2.4, con `portable.ini` junto al programa), en la carpeta `datos` junto al programa.

## Las partes

### Teclado (teclado.py)
- Usa un gancho de teclado de bajo nivel de Windows (WH_KEYBOARD_LL) con ctypes, igual que NVDA.
- La lógica del doble toque está separada en la clase `Detector`, sin nada de Windows, para poder probarla.
- Las teclas que envía el propio asistente (al escribir un dictado o cambiar el volumen) se ignoran.
- Si mientras escucha se aprieta otra tecla (por ejemplo, Control + C), deja de escuchar y descarta lo grabado.

### Escuchar (escuchar.py)
- Vosk con el modelo pequeño en español, sin internet.
- El modelo se carga en segundo plano al arrancar, en unos 2 segundos. Al terminar, dice "Kuruf listo" (hasta la 0.2.4, "Asistente listo").
- Graba solo mientras la tecla está apretada, así que se pueden decir frases con pausas.
- Usa la frecuencia propia del micrófono; Vosk la convierte solo.

### Entender (entender.py y ordenes.ini)
- Primero busca la frase exacta.
- Luego las órdenes con un dato al principio, como "abre…" o "escribe…".
- Al final busca las frases que contienen todas las palabras de una orden.
- Si no entiende, sugiere la frase más parecida. Por ejemplo: "Escuché: que ora es. ¿Quisiste decir: qué hora es?".
- ordenes.ini se puede editar con el Bloc de notas y se vuelve a leer solo cuando cambia.
- Incluye los nombres propios de programas, con formas mal reconocidas como "crom", y las carpetas personales.

### Actuar (actuar.py) y niveles de permiso

| Nivel | Qué significa | Órdenes |
|---|---|---|
| 1 | Solo responder | qué hora es, qué día es, lee el portapapeles, lee el título, batería, repite, ayuda |
| 2 | Acción segura, sin preguntar | sube y baja el volumen, abre (programas y carpetas permitidas), abre configuración, salir |
| 3 | Cambia cosas: pregunta antes | escribe (dictado); abrir una carpeta que no está permitida |
| 4 | Delicada: todavía no se permite | ninguna por ahora |

**Abrir:** busca el nombre en este orden y usa el que más se parezca:

1. Los nombres propios: los de ordenes.ini y los de la persona.
2. Las carpetas personales (Documentos, Escritorio, Descargas, Música, Imágenes, Videos).
3. Los programas del menú Inicio.

Si el parecido es bajo, sugiere en vez de abrir.

**Carpetas permitidas:**

- Las personales y las que se agregan en la configuración.
- Las personales necesitan permiso una sola vez, con la contraseña del equipo (desde 0.2.1).
- Si una orden necesita otra carpeta, pregunta. Si la persona confirma, pide la contraseña del equipo, la abre y la agrega a la lista.

**Dictado:** "escribe" y el texto.

- Lee lo que entendió y espera Control derecho + Enter. Un toque de Control derecho calla esa lectura.
- Antes de escribir, espera a que se suelten las teclas, para que Control no se mezcle con el texto.

### Hablar (voz.py)

Por defecto habla por el lector de pantalla y, si no está, por la voz del sistema.

- **Windows:**
  - Lector: NVDA, con nvdaControllerClient.dll. Usa la voz y la configuración de la persona.
  - Voz del sistema: la voz predeterminada de Windows (en este equipo, Sabina). Si no es en español, usa la primera voz en español.
- **Linux (preparado, sin probar todavía):**
  - Lector: Orca, por su control remoto D-Bus (PresentMessage, que también va al braille).
  - Voz del sistema: speech-dispatcher, la misma que usa Orca (en Debian, normalmente eSpeak NG).
- **Otras voces:** en "Opciones avanzadas de voz" aparecen todas las voces instaladas:
  - las SAPI 5, incluidas las compradas aparte;
  - las de Windows OneCore (en este equipo: Raúl, Laura, Pablo, Helena y Sabina).
  También se ajusta la velocidad.
- **Voces de pago:** el proyecto no incluye ni vende voces de propietario. Solo usa las que la persona tiene instaladas con su propia licencia, si esa licencia permite usarlas en otros programas.
- **Más adelante:** Piper, una voz neuronal libre (GPL 3 o posterior). Solo con voces de licencia libre; varias voces de Piper en español, como "Sharvard", son solo para uso no comercial.

### Confirmar que se hizo

Según la configuración:

- sonido para lo simple y frase para lo importante (por defecto);
- solo sonido;
- solo frase;
- sonido y frase.

Las órdenes de nivel 1 no necesitan confirmación, porque la respuesta misma sirve de confirmación.

### Sonidos (sonidos.py)

Por defecto suenan chasquidos de dedos:

| Aviso | Por defecto |
|---|---|
| Empieza a escuchar | un chasquido |
| Termina de escuchar | nada (enseguida suena el resultado; dos avisos seguidos se confundirían con "dos chasquidos") |
| Orden simple hecha | un chasquido |
| Orden importante hecha | dos chasquidos |
| Pide confirmación | dos chasquidos |
| Error, no entendió o canceló | tres chasquidos |

- Cada combinación se puede cambiar en la configuración, con el botón "Combinaciones de chasquidos".
- Los chasquidos están en `sonidos/chasquidos` (chasquido-1.wav, chasquido-2.wav y chasquido-3.wav). Los actuales son provisorios, generados con Python, y se reemplazan por grabaciones poniendo archivos con el mismo nombre (ver el LEEME.md de esa carpeta).
- También hay pitidos suaves y claros, generados con matemática, o la opción sin sonidos.
- Todos duran menos de 0,2 segundos y se tocan sin esperar, así no interrumpen la escucha.

### Sin conexión a internet (nucleo.py y conexion.py)

Queda preparado para cuando haya órdenes con internet; todavía no hay ninguna. En ordenes.ini, una orden con `internet = si` funciona así:

- Si no hay conexión, dice "No hay conexión a internet. Lo haré cuando vuelva la conexión." y guarda el pedido, sin repetirlo.
- Cada 20 segundos revisa si volvió la conexión. Cuando vuelve, hace los pedidos guardados.
- Recién a la tercera insistencia pregunta si quieres revisar la conexión del equipo. Si confirmas, dice el estado del modo avión, del Wi-Fi y del cable, y si Windows ve internet.
- Para saber si hay internet le pregunta a Windows (Network List Manager), sin enviar nada a internet.

### Ventana de configuración (ventana_config.py)

Se abre diciendo "abre configuración" o desde el ícono del área de notificación. Para llegar al ícono: Windows + B, buscar "Kuruf", y luego Enter o la tecla Aplicaciones.

Las opciones están en el orden de version-0.2.md:

1. Iniciar al encender.
2. Tecla para hablar y velocidad del doble toque.
3. Micrófono.
4. Voz, con un botón de opciones avanzadas para elegir la voz y la velocidad.
5. Sonidos de aviso (por defecto, chasquidos), con botones para probarlos y para cambiar las combinaciones de chasquidos.
6. IA por internet: solo queda preparada; se guarda, pero todavía no se usa.
7. Editar órdenes (abre ordenes.ini), nombres propios y carpetas permitidas (agregar una pide la contraseña del equipo).
8. Forma de confirmar.
9. Colores de las ventanas (nuevo en 0.2.1).
10. Quién usa este computador y cómo tratarte: personal o compartido, y nombre (nuevo en 0.2.1).
11. Donaciones y registro voluntario (nuevo en 0.2.1).

En el punto 3, cada micrófono tiene un punto que se ilumina, aviso hablado, "Comprobar si me escucha", "Probar: escucharme por los audífonos" y el tono avanzado. La ventana se puede desplazar si no cabe en la pantalla.

Solo usa controles estándar. Cada uno tiene su etiqueta y una letra para Alt. Enter acepta y Escape cancela.

### Inicio automático (inicio_automatico.py)
- **Windows:** valor "Kuruf" (hasta la 0.2.4, "AsistenteVozAccesible", que ahora se borra para que no quede repetido) en `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`. Es igual que NVDA y no pide permiso de administrador.
- **Linux:** archivo `~/.config/autostart/kuruf.desktop` (antes `asistente-voz.desktop`).

### Hilos
- **Principal:** wxPython, con el ícono y la ventana.
- **Teclado:** el gancho de Windows.
- **Núcleo:** atiende los eventos de a uno.
- **Vosk:** procesa el audio.
- **Voz del sistema:** SAPI.
- **Vigilar internet:** solo mientras haya pedidos esperando conexión.

Se comunican con colas y `wx.CallAfter`, así nada se congela.

## Novedades de la versión 0.2.1

### Primer inicio y perfil (ventanas_extra.py, bandeja.py)
- La primera vez que se abre, una ventana pregunta si el computador es **personal** o **compartido**.
- Si es personal, pregunta, de forma opcional, el nombre o sobrenombre. Lo usa para saludar: "Kuruf listo, Punky."
- Si es compartido, no guarda datos personales (borra el nombre) y habla de forma neutra.
- "Decidir después" (Escape) la vuelve a mostrar la próxima vez.
- Se cambia en la configuración, con el botón "Quién usa este computador y cómo tratarte", que también tiene "Borrar mi nombre".

### Permiso con la contraseña del equipo (permiso_sistema.py)
Se pide antes de dar permiso a las carpetas personales (una sola vez) y a cada carpeta nueva, tanto por voz como en la configuración.
- **Windows:**
  - Se abre la ventana de credenciales propia de Windows (CredUIPromptForWindowsCredentials).
  - Lo escrito pasa directo a Windows (LogonUser) y se revisa que sea la misma cuenta que usa el equipo.
  - La contraseña nunca se vuelve texto de Python ni se anota en el registro; la memoria se borra apenas Windows responde.
  - Con PIN puede no funcionar: entonces pide la contraseña de la cuenta.
- **Cuenta sin contraseña:** se confirma con Control derecho + Enter (este equipo está así).
- **Linux:** pkexec (polkit), que pide la contraseña de superusuario.

### Donaciones (donaciones.py, ventanas_extra.py)
- **Pedido mensual:** una vez al mes, al iniciar, se abre una ventana con "Donar", "Ya doné" y "Recordarme el próximo mes" (Escape). El primer pedido llega 30 días después de instalar. Nunca bloquea nada.
- **Cuándo deja de pedir:** "Ya doné", "Donar" o un código de agradecimiento válido apagan el pedido mensual.
- **Agradecimiento anual:** desde ahí, una vez al año, contado desde la instalación, aparece un mensaje con "Donar de nuevo" y "Ahora no".
- **Desde la configuración:** el botón "Donaciones y registro voluntario" permite donar, ingresar un código, llenar el registro voluntario y leer la política de privacidad.
- **Registro voluntario:** pide nombre, correo y tipo de uso, y se guarda solo en este equipo. Si eliges "Institución o empresa", aparece el aviso del plan empresarial.
- **Direcciones web:** están en proyecto.ini, sección [enlaces]. Si una está vacía, el asistente avisa que la página todavía no está lista.

### Códigos de agradecimiento (donaciones.py, ed25519.py, herramientas/)
- **Qué lleva un código:** 8 bytes (versión, tipo D/P/E, fecha y un número al azar) más una firma Ed25519 de 64 bytes, escritos en base32.
- **Cómo se ve:** "ASV-XXXXXX-XXXXXX-…", unos 120 caracteres. Es largo por la firma, así que está pensado para copiar y pegar.
- **Cómo se revisa:** sin internet, con la clave pública que está dentro de donaciones.py.
- **Crear códigos:** `herramientas\crear-codigo.bat` (o `codigos_agradecimiento.py codigo D`). El código queda copiado en el portapapeles.
- **Dónde está la clave privada:** `claves-privadas\clave-privada-ed25519.txt`. Está en .gitignore, y el instalador y el .deb la excluyen. **Hay que guardar un respaldo fuera del equipo.**
- **Código en el instalador:** el instalador revisa el código con `AsistenteVoz.exe --verificar-codigo` y lo deja en `%APPDATA%\AsistenteVoz\codigo-instalador.txt`. Al iniciar, el asistente lo guarda y borra ese archivo.

### Micrófono (microfono.py, ventana_config.py)
- **Punto de nivel:** cada micrófono es un botón de opción con un punto al lado. El punto es gris sin sonido, amarillo con sonido bajo y verde cuando el nivel es bueno. Los micrófonos solo se abren mientras la ventana de configuración está abierta.
- **Aviso hablado (por defecto):** al elegir un micrófono, el asistente pide hablar y, tres segundos después, dice "Te escucho bien", "Te escucho muy bajo" o "No llega sonido de este micrófono". También hay un botón "Comprobar si me escucha".
- **"Probar: escucharme por los audífonos":** durante 5 segundos, lo que entra por el micrófono sale por los audífonos.
- **Avanzado:** un tono suave, de 220 a 880 Hz, que sube y baja con la voz mientras se comprueba.

### Colores (colores.py)
- **Por defecto, los de Windows:** si Windows usa alto contraste, no se toca nada; si usa el modo oscuro, se usa la paleta oscura.
- **También se puede elegir:** normal, oscuro con letras blancas, o alto contraste (fondo negro, letras blancas y campos con letras amarillas).
- **Cuándo se nota el cambio:** se aplica al abrir cada ventana.

### Instalador para Windows (empaquetar/)
1. **Armar el programa:** PyInstaller arma `AsistenteVoz.exe` (sin consola) y `AsistenteVoz-texto.exe`, con Python incluido. Al lado van el modelo de Vosk, los sonidos, las licencias y los textos. Se excluyen los archivos ASIO y la clave privada.
2. **Compilar el instalador:** Inno Setup crea `dist\AsistenteVoz-0.2.2-instalador.exe`. Sus pasos son los de instalador-y-primer-inicio.md, más la página de privacidad y el código opcional.
3. **Licencia y permisos:** se muestran en un cuadro de texto que NVDA lee, con su casilla de aceptación. Sin marcarla, "Siguiente" explica qué falta.
4. **Dónde se instala:** por defecto en `%LOCALAPPDATA%\Programs\Asistente de voz`, sin permiso de administrador.
5. **Desinstalador:** quita el inicio automático y pregunta si borrar `%APPDATA%\AsistenteVoz`.

Comando: `.venv\Scripts\python.exe empaquetar\construir_windows.py`. Si no encuentra Inno Setup, arma solo el programa. Desde 0.2.2 también deja NVDA en `construccion\nvda` (lo descarga de nvaccess.org si falta).

### Paquete para Debian 13 Trixie (empaquetar/construir_deb.py)
- **Cómo se arma:** se arma desde Windows, en Python puro. Queda en `dist\asistente-voz_0.2.2-1_amd64.deb`.
- **Cómo se instala:** `sudo apt install ./asistente-voz_0.2.2-1_amd64.deb`.
- **Qué instala:**
  - el programa en `/opt/asistente-voz`, con vosk, sounddevice y srt en `vendor/`;
  - los comandos `asistente-voz` y `asistente-voz-texto`;
  - el ícono en el menú.
- **De qué depende:** wxPython, numpy, python3-xlib, PortAudio, speech-dispatcher y pkexec, todos de Debian. Recomienda Orca.
- **Tecla para hablar:** usa la extensión RECORD de X11, sin agregar al usuario al grupo "input". Se explica en la descripción del paquete y al instalar. No puede bloquear Enter y Escape, y no funciona en Wayland.
- **Sin probar todavía:**
  - todo el paquete, porque no hay Debian en este equipo;
  - abrir programas por nombre en Linux;
  - leer el portapapeles, el título y la batería;
  - el dictado y el volumen. Esas órdenes siguen siendo solo de Windows.

## Novedades de la versión 0.2.2

### El instalador de Windows habla (empaquetar/instalador.iss)
- **Desde que se abre:** usa la voz de Windows (SAPI 5) desde la sección [Code] de Inno Setup. Busca una voz en español; si no hay, usa la voz por defecto.
- **Sin lector de pantalla:** lee cada página (qué es, qué casillas tiene y qué teclas apretar) y además lo que tiene el foco: botones, casillas (marcada o sin marcar), opciones y campos. Revisa el foco cada 150 ms con un temporizador.
- **Con NVDA funcionando:** habla por NVDA con nvdaControllerClient.dll (32 bits, como el instalador), para no hablar con dos voces. Espera 0,7 segundos después de cambiar de página, para que NVDA lea primero el foco.
- **Con JAWS:** habla por JAWS (FreedomSci.JawsApi). **Con el Narrador:** no habla encima; el Narrador ya lee el instalador.
- **Teclas:** F5 repite lo último que dijo; F6 lee el texto completo de la página (licencia, permisos, privacidad o resumen); Control lo calla. Botón "Repetir (F5)" con Alt + R.
- **Avisos:** cada mensaje (casilla sin marcar, salir, código no válido) también se dice, con las teclas para responder.
- **Página "Este computador no tiene lector de pantalla":** aparece solo si no encuentra NVDA, JAWS ni el Narrador. Ofrece:
  1. Instalar NVDA: abre el instalador oficial de NVDA que va dentro (70 MB). NVDA empieza a hablar solo, como copia temporal, y desde su ventana se puede instalar en el computador (eso sí pide permiso de administrador).
  2. Activar el Narrador de Windows.
  3. Seguir sin lector de pantalla: el instalador va leyendo.
- **Orden de los archivos:** la pieza de NVDA y los textos van primero, para que el instalador se abra al tiro aunque use compresión sólida.

### Linux: instalación desde pendrive (empaquetar/construir_deb.py)
- Además del .deb, arma `dist\pendrive-linux` con:
  - `instalar-asistente.desktop`: se abre con doble clic y lanza el script en una terminal.
  - `instalar-asistente.sh`: habla desde el inicio con spd-say o espeak-ng (si Orca está funcionando, solo escribe: Orca lo lee). Ofrece activar Orca, explica cada paso, pide la contraseña con pkexec e instala el .deb con apt-get. Al final ofrece abrir el asistente. En cada pregunta: s y Enter para sí, Enter para no, r y Enter para repetir.
  - `LEEME.txt`: los pasos y el comando de respaldo `sudo apt install ./asistente-voz_0.2.2-1_amd64.deb`.
- El .deb recomienda orca y xclip (o xsel). speech-dispatcher va como dependencia obligatoria, porque sin él no hay voz.
- **Primer inicio en Linux** (bandeja.py y lectores.py): si no hay lector de pantalla funcionando y Orca está instalado, el asistente lo dice en voz alta y ofrece activarlo, antes de mostrar cualquier otra ventana. Activarlo enciende Orca y deja la opción de GNOME y Cinnamon para las próximas sesiones.

### Lectura propia del asistente (lectura.py)
Para cuando no hay lector de pantalla. Usan la voz del asistente:
- "lee el título": el título de la ventana activa.
- "lee la selección": lo marcado. En Windows copia con Control + C y después deja el portapapeles como estaba (todos los formatos que se pueden copiar). En consolas no lo hace, porque ahí Control + C corta el programa. En Linux lee la selección primaria con xclip, xsel o wl-paste, sin tocar el portapapeles.
- "lee lo copiado": el texto del portapapeles.
- "dónde estoy": el programa (su nombre, como "Bloc de notas") y la ventana.

### Qué no se pudo probar en la 0.2.2
- Todo lo de Linux: el .deb, la carpeta para pendrive, la voz con spd-say, pkexec, Orca y la lectura con xclip.
- La voz SAPI del instalador sin lector de pantalla, el modo con JAWS y el Narrador, y la instalación de NVDA desde el instalador: este equipo tiene NVDA funcionando.
## Novedades de la versión 0.2.3

### Atajos con Control derecho (atajos.py, teclado.py, nucleo.py)
Mientras se mantiene Control derecho:
- **F11** lee el nombre de la ventana activa.
- **F12** abre la consola para escribir órdenes (Enter las envía; las respuestas aparecen ahí y se dicen).
- **Insert** abre la configuración. Si NVDA usa Insert como su tecla, se usa **Bloq Mayús** (se lee de nvda.ini, NVDAModifierKeys: 1 Bloq Mayús, 2 y 4 Insert).
- **R** lee recomendaciones y órdenes, en tres partes; vuelve a empezar después de 90 segundos.
- **Escape**: si hay algo esperando respuesta, lo cancela; si no, abre la ventana "¿Seguro?" para cerrar.
Todas se cambian en Configuración → Atajos de teclado (sin repetir teclas). Control derecho + Shift + Q sigue cerrando directo.

### Entender (entender.py)
Nuevo paso 2b, antes de "contiene todas las palabras": **detectores** (campo detector en ordenes.ini) que reconocen fechas, cuentas y consultas de la agenda dichas de cualquier forma.

### Fechas y feriados (fechas.py, numeros.py)
Reglas propias en español más dateparser (BSD) como respaldo. Feriados de Chile calculados: Pascua, solsticio de invierno (Pueblos Indígenas), traslados a lunes de la Ley 19.668. "Este lunes" es esta semana; "el lunes" dicho un lunes es el siguiente. Horas de 1 a 7 sin "de la mañana" se entienden de la tarde.

### Agenda (agenda.py) y calendarios (calendarios.py)
agenda.json en la carpeta de datos, con escritura segura. Crear, consultar, próximo evento, mover y borrar (borrar siempre pregunta). Un hilo revisa cada 20 segundos y avisa con el sonido de "importante" (con los minutos de anticipación elegidos). Exporta e importa .ics. La conexión con Google, Outlook, iCloud y CalDAV está **preparada pero no conectada**.

### Saludo, despedidas y entretención (entretencion.py)
Saludo según la hora al iniciar. Diez despedidas al cerrar o al apagar Windows (EVT_QUERY_END_SESSION); se apagan en el Perfil. Chistes en orden y sin repetir en cada sesión (los negros solo con su propia orden y no aparecen en la ayuda), manifiesto, recetas paso a paso y el ciclo de "canta una canción". Todo provisorio y editable.

### Diccionario (diccionario.py, diccionario_local.py)
"Qué significa X": primero busca en el diccionario local (SQLite) si existe; si no, en la API de es.wiktionary.org. Solo envía la palabra. La instalación completa solo deja preparado el proceso: el volcado se descarga y se arma desde la configuración.

### IA preparada (proveedores_ia.py, credenciales.py)
Ventana con la lista de servicios (DeepSeek, Hugging Face, OpenRouter, Groq, Gemini, Mistral, Claude, OpenAI, compatible, Ollama, LM Studio). La clave se guarda cifrada en el Administrador de credenciales (o secret-tool en Linux), nunca en config.ini. **No se conecta todavía.**

### Configuración
Las ventanas secundarias escriben en un ConfigTemporal: sus cambios se guardan al aceptar la configuración (las claves y los eventos, al momento). Nuevo "Ayuda y contacto" (también F1): enviar un error con el registro, comentario, contacto, donaciones y desinstalar. config.ini y ordenes.ini se leen aunque el Bloc de notas los guarde con BOM.

### Instalador
Página "Tipo de instalación": liviana (recomendada) o completa. Escribe instalacion.txt; el asistente lo lee al iniciar, lo guarda en la configuración y lo borra.

### Qué no se pudo probar en la 0.2.3
- Los atajos reales con el teclado y las ventanas con NVDA (se probaron creándolas y con pruebas automáticas).
- La despedida al apagar Windows.
- Armar el diccionario completo (no se descargó el volcado, de unos cientos de MB).
- Todo lo de Linux.

## Novedades de la versión 0.2.4

### Idioma (textos.py, configuracion.py, principal.py)
- `[general] idioma` en config.ini: `es` (por defecto) o `en`. Se elige en el instalador o en la configuración
  ("Idioma / Language"); se cambia sin reiniciar (`Nucleo.cambiar_idioma`: textos, órdenes, modelo y voz).
- `textos.t(clave)` busca el texto en textos_<idioma>.ini; si falta, usa el español. Las listas desplegables
  se traducen con claves `opcion.<lista>.<valor>`.
- Cada idioma tiene su modelo de Vosk (`modelo_para`) y su archivo de órdenes (`ordenes_para`). En inglés hay
  órdenes básicas; fechas, agenda, diccionario, recetas y chistes siguen solo en español.
- El instalador deja `idioma.txt` en la carpeta de datos; `principal.leer_idioma_instalador` lo pasa a
  config.ini y lo borra, como instalacion.txt.
- La voz de Windows busca una voz del idioma (voz.py, `_es_del_idioma`).

### Instalador (empaquetar/instalador.iss)
- Lo primero es una ventana propia "Idioma / Language" (lista Español / English), que se lee en voz alta.
  La ventana de idioma de Inno Setup aparece antes de que corra el código, así que no puede hablar: por eso
  `ShowLanguageDialog=no`. Si se elige English, el instalador se vuelve a abrir con `/LANG=en`.
- Todos los textos propios están en `[CustomMessages]` (es. y en.).
- La casilla final es "Abrir el asistente y el tutorial ahora" (`AsistenteVoz.exe --tutorial`).

### Tutorial (tutorial.py, ventanas_herramientas.Tutorial, bandeja.py)
- Se abre al terminar la instalación y cada vez que arranca, después del saludo (`Nucleo.saludo_dicho`),
  salvo que se marque "No volver a mostrar este tutorial al iniciar" (`[tutorial] mostrar_al_iniciar`).
- Cada parte es un cuadro de solo lectura que recibe el foco con Tab (`CuadroPaso`); el asistente además lo
  lee en voz alta. "Practicar ahora" espera que digas hola (`Nucleo.empezar_practica`).
- Los atajos que dice salen de atajos.py, con lo que está configurado.
- Control derecho + T (configurable) y la orden "tutorial" lo abren.

### Desinstalar (ventanas_herramientas.desinstalar)
- Una sola función, usada por la configuración y por Ayuda y contacto. Pregunta primero con `PreguntaSegura`
  (foco en No; también responde a Control derecho + Enter o Escape, por `Nucleo.ventana_pregunta`).
- Instalado: abre unins000.exe y cierra el asistente. Portable: explica que basta con borrar la carpeta y
  ofrece borrar solo la carpeta `datos`.

### Versión portable (configuracion.es_portable, construir_windows.py --portable)
- Con `portable.ini` junto al programa: datos en `datos`, sin inicio automático, sin escribir en el registro
  ni guardar claves en el Administrador de credenciales.
- La primera vez pregunta el idioma hablando en los dos ("Español: aprieta 1. English: press 2") y después
  abre el tutorial.
- `construir_windows.py --portable` (o `--solo-portable`) arma `dist\AsistenteVoz-VERSIÓN-portable` y su .zip,
  con la carpeta NVDA (instalador de NVDA y su licencia) y LEEME.txt.

### Control derecho + F11
- Ahora dice el programa y el título: "Brave: Gmail" (`Acciones.titulo_con_programa`).

## Novedades de la versión 0.2.5

Manda version-0.2.5.md.

### Nombre provisorio Kuruf (asistente/__init__.py, textos_*.ini, empaquetar/)
- `NOMBRE = "Kuruf"`. Textos, instalador, accesos directos, .deb y portable usan Kuruf. El paquete de Python sigue
  siendo `asistente`.
- Archivos: Kuruf.exe, Kuruf-texto.exe, Kuruf-VERSIÓN-instalador.exe, Kuruf-VERSIÓN-portable(.zip),
  kuruf_VERSIÓN-1_amd64.deb (Replaces/Conflicts/Provides asistente-voz). Mutex `Local\Kuruf`.
- Orden "cómo te llamas" / "quién eres" (accion `nombre`, texto `actuar.nombre`).

### Datos (configuracion.migrar_datos_viejos, principal.py)
- Antes de abrir el registro, copia `%APPDATA%\AsistenteVoz` a `%APPDATA%\Kuruf` una sola vez (marca
  migrado-desde-AsistenteVoz.txt), sin pisar archivos ni borrar la carpeta vieja. No corre en portable ni en pruebas.

### Inicio automático (inicio_automatico.py e instalador.iss)
- Valor "Kuruf"; "AsistenteVozAccesible" se borra al iniciar, al activar o desactivar, en el instalador y en el
  desinstalador.

### Ícono (iconos/, herramientas/crear_iconos.py, icono_tema.py, bandeja.py)
- La K se dibuja con tres figuras convexas, con suavizado de 8×8 muestras por píxel, y se escriben PNG e ICO a mano.
- La bandeja carga kuruf-negra.ico o kuruf-blanca.ico según SystemUsesLightTheme y SPI_GETHIGHCONTRAST, en el
  tamaño de íconos chicos del sistema, y revisa el tema cada 3 segundos con un wx.Timer.

### Equipo limpio
- Sin rutas fijas al equipo de construcción. Las DLL de Visual C++ que pide el programa van dentro; win32ui
  (único que pedía mfc140u.dll) queda excluido en asistente.spec.

## Novedades de la versión 0.2.6

Manda version-0.2.6.md.

### COM sin comtypes (com.py)
- `Interfaz` llama métodos COM por su número en la tabla virtual con ctypes (UI Automation, Core Audio,
  IPolicyConfig). `crear(clsid, iid)` con CoCreateInstance; `VARIANT` de 24 bytes con `.valor()`.

### Dictado (dictado.py, teclado.py, nucleo.py)
- `Detector`: con Control derecho apretado, la tecla "atajo_dictar" (barra espaciadora) manda `dictar_empezar` al
  bajar y `dictar_terminar` al soltarla o al soltar Control; Escape manda `dictar_cancelar`. La tecla se bloquea.
- `foco_editable()`: UI Automation (GetFocusedElement y propiedades ControlType, IsEnabled, IsKeyboardFocusable,
  ValuePattern.IsReadOnly, ClassName) y `decidir()`; respaldo con el cursor de texto (GetGUIThreadInfo). Linux: pyatspi.
- `convertir()` pasa las palabras de dictado a signos; `escribir()` usa SendInput con KEYEVENTF_UNICODE (Linux: xdotool).
- `Nucleo.dictar()` pregunta (o escribe directo con dictado/sin_confirmar) y revisa que la ventana no haya cambiado.

### Confirmar con vuelta atrás (nucleo.preguntar_con_reversa)
- Hace el cambio, pregunta "si me escuchas..." y, con un threading.Timer, manda el evento "reversa" a los 15 segundos.
  Confirmar lo deja; cancelar o vencer lo deshace. Lo usan la salida de sonido y el micrófono.

### Acciones nuevas (acciones_nuevas.py)
- `AccionesNuevas` es una clase base de `Acciones` (actuar.py), para no agrandar más actuar.py. Guarda el contexto
  de la última búsqueda y de Wikipedia en `nucleo.contexto`.
- buscar_archivos.py: `interpretar()` saca tipo, mes y "que digan"; Windows Search con ADODB
  (Provider=Search.CollatorDSO), rutas desde System.ItemUrl (las "Display" vienen traducidas, como C:\Usuarios) y la
  fecha desde os.stat (el índice la guarda en hora universal). Respaldo: búsqueda simple con 8 segundos de límite.
- internet.py (buscadores) y wikipedia.py (API REST page/summary y extracts, con User-Agent genérico).
- info_archivo.py: selección del Explorador y del escritorio con Shell.Application (ventana por HWND; escritorio con
  FindWindowSW), formato con SHGetFileInfo, rutas de programas por App Paths, menú Inicio (.lnk) y Program Files.
- sistema.py: netsh (salida en codificación OEM), Bluetooth con Windows.Devices.Radios por PowerShell, Core Audio
  (IMMDeviceEnumerator, IAudioEndpointVolume) e IPolicyConfig (interfaz no documentada de Windows, la misma que usan
  los programas de audio conocidos) para cambiar el dispositivo predeterminado. Linux: nmcli, bluetoothctl, pactl.
- servicios.py: `SERVICIOS` (13 conexiones, todas apagadas en el ESQUEMA de configuracion.py), Open-Meteo,
  mindicador.cl, RSS, radio-browser y MINSAL. `SinConexion` → "No hay conexión a internet".

### Ventanas
- ventana_avanzada.py: `ConfiguracionAvanzada`, con desplazamiento, una casilla "Activar" y campos por conexión.
  Las claves van a credenciales.py (tipo "conexion"). ventana_config.py suma "Escribir el dictado sin preguntar",
  el buscador y el botón "Configuración avanzada...".

### Más liviano
- diccionario.py importa sqlite3 y urllib.request dentro de las funciones; los módulos nuevos se importan al usarse.
- asistente.spec: más excludes y upx=False.

## Novedades de la versión 0.2.8

- **proteccion.py:** sys.excepthook y threading.excepthook anotan el error y Kuruf sigue; faulthandler deja
  las caídas graves en fallas.log. VentanaConfiguracion.detener() apaga medidores, tono y CallLater pendientes.
- **consola.py:** la consola nueva (HistorialConsola en historial_consola.txt, Tab, eco, autocorrector).
- **autocorrector.py:** diccionario Hunspell expandido por herramientas/crear_diccionario.py a huellas
  uint64 ordenadas (diccionarios/palabras_es.huellas.npy) que se buscan con numpy.searchsorted; candidatas
  de una edición (Norvig) con prioridades para tildes, palabras de Kuruf y errores de sonido.
- **entender.py:** entender_escrito() corrige palabras contra el vocabulario de las órdenes antes de entender.
- **historial.py:** las últimas 10 acciones (Control derecho + U, "qué hiciste").
- **nombres_dispositivos.py y acciones_028.py:** nombres simples numerados, apodos (apodos_dispositivos.json).
- **sonidos.py:** banco "identificables" (IDENTIFICABLES), generado al iniciar.
- **colores.py:** paleta "kuruf", letra grande, bordes y foco amarillo dibujados en EVT_PAINT.
- **descripciones.py:** descripción accesible MSAA (IAccPropServices) y decirla sin lector.
- **actualizaciones.py y ed25519.py:** GitHub Releases, SHA256SUMS.txt firmado con Ed25519
  (herramientas/firmar_release.py), instalación silenciosa con /REABRIR=1 y --actualizado.
- **instalador.iss:** versión instalada (Reparar, Actualizar o avisar si es más nueva) y estilo oscuro.

## Novedades de la versión 0.2.9

- **proteccion.py:** en Windows, faulthandler revisa solo el hilo de la falla (`TODOS_LOS_HILOS`): recorrer
  los otros hilos ante el aviso de COM 0x8001010d cerraba Kuruf al abrir la consola.
- **foco.py:** `forzar_primer_plano` (SetForegroundWindow, AttachThreadInput y la tecla Alt) y
  `permitir_primer_plano` (AllowSetForegroundWindow desde el gancho). bandeja.traer_al_frente lo usa para
  todas las ventanas y reintenta tres veces.
- **teclado.py:** el gancho se reinstala cada minuto (WM_TIMER en su propio hilo); ATAJOS_CON_SHIFT.
- **red.py:** contexto TLS compartido (Windows + certifi, siempre verificando) para todas las conexiones.
- **cambio_rapido.py:** Control derecho + M (micrófono de Kuruf) y Control derecho + F9 (salida de Windows).
- **instalador.iss:** IdiomaAnterior (no pregunta el idioma al actualizar) y CerrarKuruf en PrepareToInstall
  (WM_QUERYENDSESSION y WM_ENDSESSION con ENDSESSION_CLOSEAPP; lo vuelve a abrir con DebeReabrir).

## Novedades de la versión 0.2.10

Manda version-0.2.10.md.

- **cambio_rapido.py:** Control derecho + M también cambia el micrófono predeterminado de Windows
  (`_cambiar_predeterminado`, con IPolicyConfig en los tres usos, y lo comprueba). Si falla, se queda y avisa.
- **sistema.py:** en Linux, si no hay pactl usa wpctl (`leer_wpctl_status`, `wpctl set-default`).
- **atenuar.py:** `Atenuador` con hilo propio y contador (bajar/subir anidados). Windows: sesiones de audio de
  todas las salidas activas (IAudioSessionManager2, ISimpleAudioVolume); Linux: `pactl list sink-inputs`.
  Lista `NO_BAJAR` (lectores de pantalla y Kuruf). Protecciones: `volumenes_bajados.json` + `recuperar()` al
  abrir, `al_cerrar()` con atexit y un temporizador de 90 segundos. El oído llama `al_abrir`/`al_cerrar`.
- **lugares.py + lugares.ini:** tabla de lugares con acciones para windows, cinnamon y xfce (programa,
  alternativas con |, uri:, shell:, carpeta:, teclas:, ninguno) y notas. Detector `lugar` en entender.py.
- **dialogos.py + acciones_0210.py:** UI Automation (FindAll de botones, enlaces y botones divididos; Invoke o
  LegacyIAccessible) y AT-SPI en Linux. Lista de palabras delicadas (`PELIGROSAS`): esos botones se preguntan
  con `_preguntar(solo_tecla=True)` y solo se confirman con Control derecho + Enter. Órdenes con `exacta=si`
  en ordenes.ini (no se buscan dentro de otras frases).
- **escuchar.py:** modelo bajo demanda (`bajo_demanda`, `cargar`, `descargar`, temporizador de descarga). El
  audio espera en una cola mientras el modelo carga, en el hilo "vosk".
- **Modo liviano** (`[rendimiento] liviano`) y `mantener_reconocimiento`: ver `Nucleo.aplicar_rendimiento`.
- **herramientas/medir_recursos.py:** mide arranque, memoria, procesador e hilos (ver version-0.2.10.md).

## Kuruf Agent (planificación, sin construir)

Idea: un programa futuro, de pago, con IA local, que ayude a Kuruf con pedidos que Kuruf no entiende solo.

### Interfaz interna: conector.py

El núcleo ya tiene una puerta pequeña (`nucleo.conector`), sin hilos ni librerías nuevas:

- `ordenes()`: la lista de órdenes que Kuruf conoce (clave, frases y si llevan parámetro).
- `entender(texto)`: qué orden sería ese texto, sin ejecutarla (o None).
- `pedir(texto)`: pide una orden a Kuruf. Solo pasa si Kuruf la entiende, y entra por la misma cola que la voz:
  sigue todas las reglas de seguridad (permisos, preguntas, botones delicados con Control derecho + Enter).
- `decir(texto)`: decir algo con la voz de Kuruf.
- `conectar_ayudante(funcion)`: el ayudante recibe lo que Kuruf no entendió y devuelve hasta `MAXIMO_PEDIDOS`
  (5) órdenes de Kuruf. Sin ayudante, todo sigue igual.

Así el Agent nunca ejecuta nada por fuera de Kuruf: solo puede pedir órdenes que Kuruf ya sabe hacer.

### Nota de licencia (revisar con un abogado)

Kuruf tiene licencia GPL 2 o posterior. Hay dos caminos:

1. **Kuruf Agent incluye código de Kuruf** (lo copia, lo importa o se arma junto como un solo programa): entonces
   Kuruf Agent también debe ser GPL, con su código disponible para quien lo reciba. Igual se puede cobrar: por la
   descarga, por el servicio, por soporte o por los modelos de IA (los modelos pueden tener su propia licencia si
   son archivos de datos aparte).
2. **Kuruf Agent es un programa separado** que se comunica con Kuruf sin copiar su código (por ejemplo, por un
   canal local con mensajes simples, como una tubería o un puerto local): entonces puede tener otra licencia.
   Para esto, conector.py tendría que ofrecerse por ese canal, no como una librería que el Agent importa.

**Esto debe revisarse con un abogado** antes de decidir, porque el límite entre "un solo programa" y "programas
separados" en la GPL depende de cómo se comuniquen en la práctica.

## Próximos pasos (versión 0.3)
- Complemento pequeño de NVDA, para ejecutar los comandos propios de NVDA (leer todo, leer la línea, leer la selección) por voz.
- Primera conexión real con una IA, con los niveles de permiso.
- Linux: probar la voz por Orca y speech-dispatcher, y hacer una tecla para hablar que funcione en Wayland.
- Reemplazar los chasquidos provisorios por grabaciones.
