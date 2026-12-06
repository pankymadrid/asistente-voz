# Arquitectura del asistente (versión 0.2)

La versión 0.2 es el **núcleo independiente** del camino 4 (híbrido) de informe-referencias.md.
El complemento pequeño de NVDA queda para la versión 0.3.
Lo que manda sobre el comportamiento es version-0.2.md.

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
  sonidos/chasquidos/      chasquido-1, -2 y -3.wav (provisorios; se pueden reemplazar por grabaciones)
  pruebas/                 pruebas automáticas
  licencias/               licencias de terceros
```

La configuración, el registro y los pitidos se guardan en la carpeta de datos del usuario: `%APPDATA%\AsistenteVoz`.

## Las partes

### Teclado (teclado.py)
- Usa un gancho de teclado de bajo nivel de Windows (WH_KEYBOARD_LL) con ctypes, igual que NVDA.
- La lógica del doble toque está separada en la clase `Detector`, sin nada de Windows, para poder probarla.
- Las teclas que envía el propio asistente (al escribir un dictado o cambiar el volumen) se ignoran.
- Si mientras escucha se aprieta otra tecla (por ejemplo, Control + C), deja de escuchar y descarta lo grabado.

### Escuchar (escuchar.py)
- Vosk con el modelo pequeño en español, sin internet.
- El modelo se carga en segundo plano al arrancar, en unos 2 segundos. Al terminar, el asistente dice "Asistente listo".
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
- Si una orden necesita otra carpeta, pregunta. Si la persona confirma, la abre y la agrega a la lista.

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

Se abre diciendo "abre configuración" o desde el ícono del área de notificación. Para llegar al ícono: Windows + B, buscar "Asistente de voz", y luego Enter o la tecla Aplicaciones.

Las opciones están en el orden de version-0.2.md:

1. Iniciar al encender.
2. Tecla para hablar y velocidad del doble toque.
3. Micrófono.
4. Voz, con un botón de opciones avanzadas para elegir la voz y la velocidad.
5. Sonidos de aviso (por defecto, chasquidos), con botones para probarlos y para cambiar las combinaciones de chasquidos.
6. IA por internet: solo queda preparada; se guarda, pero todavía no se usa.
7. Editar órdenes (abre ordenes.ini), nombres propios y carpetas permitidas.
8. Forma de confirmar.

Solo usa controles estándar. Cada uno tiene su etiqueta y una letra para Alt. Enter acepta y Escape cancela.

### Inicio automático (inicio_automatico.py)
- **Windows:** valor "AsistenteVozAccesible" en `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`. Es igual que NVDA y no pide permiso de administrador.
- **Linux:** archivo `~/.config/autostart/asistente-voz.desktop`.

### Hilos
- **Principal:** wxPython, con el ícono y la ventana.
- **Teclado:** el gancho de Windows.
- **Núcleo:** atiende los eventos de a uno.
- **Vosk:** procesa el audio.
- **Voz del sistema:** SAPI.
- **Vigilar internet:** solo mientras haya pedidos esperando conexión.

Se comunican con colas y `wx.CallAfter`, así nada se congela.

## Próximos pasos (versión 0.3)
- Complemento pequeño de NVDA, para ejecutar los comandos propios de NVDA (leer todo, leer la línea, leer la selección) por voz.
- Primera conexión real con una IA, con los niveles de permiso.
- Linux: probar la voz por Orca y speech-dispatcher, y hacer una tecla para hablar que funcione en Wayland.
- Reemplazar los chasquidos provisorios por grabaciones.
