# Informe de referencias: NVDA y Orca (para la versión 0.2)

Fecha: 6 de diciembre de 2026.
Código revisado (copias en C:\Users\felip\asistente\referencias):

- NVDA: rama master de github.com/nvaccess/nvda. La versión estable actual es la 2026.3.2.
- Orca: rama main de gitlab.gnome.org/GNOME/orca. Es la versión 52 alfa.

En esta orden no se cambió el código del asistente.

---

## a. Cómo están organizados los comandos de teclado

### NVDA

- **Dónde se definen:** cada comando es una función de Python cuyo nombre empieza con `script_`.
  - Los comandos generales están en `source/globalCommands.py`.
  - Los de cada programa (Word, Excel, Chrome, etc.) están en `source/appModules/`.
  - Los de los complementos están en "global plugins".
- **Cómo se asignan:** sobre cada función se pone un decorador `@script(...)`. Ese decorador lleva la descripción, la categoría y la tecla. Por ejemplo, `gesture="kb:NVDA+t"` para el título.
  - Cuando el comando cambia según el teclado, lleva dos teclas: `kb(desktop):NVDA+upArrow` para el diseño de escritorio y `kb(laptop):NVDA+l` para el de portátil.
- **Tecla NVDA:** es configurable (Insert, Insert extendido o Bloq Mayus), en `source/keyboardHandler.py`.
- **Según el idioma:** cada idioma puede cambiar teclas con un archivo `gestures.ini`. El de español está en `source/locale/es/gestures.ini`. Por ejemplo, usa la tecla del acento agudo en portátil, y Control+N para negrita en Word en vez de Control+B.
- **Cómo se personaliza:** desde el menú de NVDA, en Preferencias, "Gestos de entrada". Los cambios se guardan en el `gestures.ini` de la carpeta de configuración del usuario.
  - El orden de prioridad es: primero el usuario, luego el idioma y al final lo que trae el código (`source/inputCore.py`).
- **Apretar varias veces:** muchos comandos cambian si se aprietan dos o tres veces. Por ejemplo, una vez lee y dos veces deletrea.
- **Ayuda de teclado:** NVDA+1 activa el modo en que cada tecla dice qué hace, sin hacerlo.

### Orca

- **Dónde se definen:** cada función de Orca tiene un archivo `*_command_definitions.py` en `src/orca/`. Por ejemplo, `say_all_presenter_command_definitions.py` o `system_information_presenter_command_definitions.py`.
  - En esos archivos cada comando es un `KeyboardCommand` con un nombre interno, como `presentTimeHandler`.
- **Cómo se asignan:** cada comando tiene dos teclas, una para escritorio (`desktop_keybinding`) y otra para portátil (`laptop_keybinding`). Se crean con `KeyBinding("t", ORCA_MODIFIER_MASK, click_count=2)`, que también sirve para apretar dos veces.
  - Todo esto lo organiza `command_manager.py`.
  - Muchos comandos existen pero no traen tecla, como leer el portapapeles o salir de Orca.
- **Tecla Orca:** en escritorio es Insert. En portátil es Bloq Mayus (`["Caps_Lock", "Shift_Lock"]` en `command_manager.py`).
- **Cómo se personaliza:** en Preferencias de Orca (Orca+Espacio), en la página de atajos. Los ajustes se guardan en GSettings/dconf, el sistema de configuración de GNOME, y se pueden tener perfiles.
- **Ayuda de teclado:** Orca+H activa el "modo aprendizaje".
- **Control remoto:** los comandos también se pueden ejecutar desde otro programa por D-Bus (`docs/remote-controller.md`).

### Tabla de comandos comunes

"Esc." es el diseño de escritorio y "Port." el de portátil. "Num" es una tecla del teclado numérico.

| Acción | NVDA | Orca | ¿Se parecen? |
|---|---|---|---|
| Leer todo desde el cursor | Esc.: NVDA+Flecha abajo. Port.: NVDA+A | Esc.: Num Más. Port.: Orca+Punto y coma | No |
| Leer la línea actual | Esc.: NVDA+Flecha arriba. Port.: NVDA+L (dos veces deletrea) | Esc.: Num 8. Port.: Orca+I (revisión plana; dos veces deletrea) | Mismo patrón |
| Leer la selección | Esc.: NVDA+Shift+Flecha arriba. Port.: NVDA+Shift+S | Orca+Shift+Flecha arriba | Sí, en escritorio |
| Leer el portapapeles | NVDA+C | Existe, pero sin tecla | No aplica |
| Hora (dos veces: fecha) | NVDA+F12 | Orca+T | Mismo patrón |
| Título de la ventana | NVDA+T | Esc.: Orca+Num Intro. Port.: Orca+Slash | No |
| Barra de estado | Esc.: NVDA+Fin. Port.: NVDA+Shift+Fin | Lo mismo que el título, apretado dos veces | No |
| Dónde estoy / foco actual | NVDA+Tab | Esc.: Num Intro. Port.: Orca+Intro | No |
| Leer toda la ventana | NVDA+B | Num Más dos veces (revisión plana) | No |
| Detener la voz | Control | Cualquier tecla, incluido Control | Sí |
| Pausar o silenciar la voz | Shift pausa. NVDA+S cambia el modo de voz | Orca+S activa o desactiva la voz | Parecido |
| Ayuda de teclado | NVDA+1 | Orca+H | Mismo patrón |
| Menú o preferencias | NVDA+N | Orca+Espacio | No |
| Salir | NVDA+Q | Existe, pero sin tecla | No |
| Modo dormir (no leer) | Esc.: NVDA+Shift+S. Port.: NVDA+Shift+Z | Control+Alt+Shift+Q | No |
| Dejar pasar la próxima tecla | NVDA+F2 | Alt+Retroceso activa el modo de paso | Parecido |
| Batería | NVDA+Shift+B | Existe, pero sin tecla | No aplica |

**Conclusión:** las ideas son las mismas, pero las teclas casi nunca coinciden. Lo que sí comparten los dos:

- Una tecla especial propia (NVDA u Orca), que en portátil es Bloq Mayus.
- Dos diseños de teclado, escritorio y portátil.
- Apretar dos o tres veces para obtener más detalle.
- Un modo de ayuda que dice qué hace cada tecla.
- Control para callar la voz.

---

## b. Propuesta de comandos y frases para el asistente

**Principio:** el asistente no debe robarle teclas al lector de pantalla. Si la persona ya sabe NVDA+T o Orca+T, esas teclas siguen funcionando igual. El asistente agrega la voz como otra forma de pedir lo mismo, y usa muy pocas teclas propias.

### Teclas propias del asistente (propuesta inicial, configurable)

| Acción | Tecla propuesta | Por qué |
|---|---|---|
| Hablarle al asistente | Mantener apretado Control + Alt + Espacio; al soltar, termina de escuchar | Ni Windows, ni NVDA, ni Orca la usan por defecto. Se puede apretar con una sola mano |
| Callar al asistente | Control | Es lo mismo que en NVDA y Orca |
| Ayuda de teclado del asistente | Control + Alt + Espacio dos veces rápido | Imita "apretar dos veces" |
| Configuración | Frase "abre configuración", o el ícono en el área de notificación | Evita gastar otra tecla |
| Cerrar el asistente | Control + Alt + Shift + Espacio, o la frase "salir" | No choca con otros atajos conocidos |

Atención: hay que probar estas teclas en tu equipo antes de fijarlas. Hay que evitar Control + Alt + letra, porque en teclado español Control + Alt es AltGr: por ejemplo, AltGr + Q escribe la arroba. También hay que evitar Control + Windows + letra, porque Windows las usa para el Narrador y otras funciones.

### Frases de voz con los mismos nombres que usan NVDA y Orca

Cada frase acepta varias formas. Entre paréntesis está el comando equivalente.

| Frase (y variantes) | Qué hace | Equivale a |
|---|---|---|
| "lee todo", "léelo todo" | Leer desde el cursor | NVDA+Flecha abajo / Num Más |
| "lee la línea", "qué dice aquí" | Leer la línea actual | NVDA+Flecha arriba |
| "deletrea la línea" | Deletrear la línea | El mismo comando, apretado dos veces |
| "lee la selección", "qué seleccioné" | Leer lo seleccionado | NVDA+Shift+Flecha arriba / Orca+Shift+Flecha arriba |
| "lee el portapapeles", "qué copié" | Leer el portapapeles | NVDA+C |
| "qué hora es" / "qué día es" | Hora / fecha | NVDA+F12 / Orca+T |
| "lee el título", "dónde estoy" | Título de la ventana | NVDA+T |
| "lee la barra de estado" | Barra de estado | NVDA+Fin |
| "lee la ventana" | Leer toda la ventana | NVDA+B |
| "batería" | Estado de la batería | NVDA+Shift+B |
| "cállate", "silencio" | Detener la voz | Control |
| "repite" | Repetir lo último | NVDA+X |
| "ayuda", "qué puedo decir" | Lista de órdenes | NVDA+1 / Orca+H |
| "abre configuración" | Configuración del asistente | NVDA+N / Orca+Espacio |
| "salir" | Cerrar el asistente | NVDA+Q |

**Cómo se ejecutan:**

- **En NVDA:** el asistente le pide a NVDA que ejecute su propio comando. Así se respeta la voz, el idioma y la configuración de la persona. Para esto conviene tener un complemento pequeño de NVDA (ver la sección c), porque nvdaControllerClient solo sirve para hablar, no para ejecutar comandos.
- **En Orca:** se ejecuta el mismo comando por D-Bus, que Orca ya trae.
- **Sin lector de pantalla:** el asistente lo hace por su cuenta, con la hora, el título de la ventana y el portapapeles.

---

## c. ¿Desactivar NVDA u Orca, o convivir con ellos?

**Respuesta: convivir.** Desactivarlos sería un error, por tres razones:

1. El lector de pantalla hace cosas que el asistente no puede reemplazar: leer cada control, el braille, la navegación por la web y los documentos.
2. Las personas ya tienen su voz, su velocidad y sus atajos configurados.
3. Si el asistente falla, la persona no debe quedarse sin acceso a su equipo.

Hay que cuidar tres cosas para convivir bien:

- **El micrófono no debe escuchar a NVDA.** Al apretar la tecla de hablar, el asistente le pide a NVDA que se calle. NVDA ya tiene la función cancelSpeech, y la versión 0.1 ya lo hace.
- **No hablar los dos a la vez.** Si NVDA u Orca están activos, el asistente habla a través de ellos. NVDA usa nvdaControllerClient y Orca usa D-Bus con el método SpeakMessage o PresentMessage.
- **No robar teclas,** como se explicó en la sección b.

### Los caminos posibles

| Camino | Ventajas | Desventajas |
|---|---|---|
| **1. Complemento (add-on) de NVDA** | Ejecuta directamente los comandos de NVDA. Las teclas se cambian en el mismo diálogo de "Gestos de entrada". Se instala desde la Tienda de complementos. Usa la voz de NVDA sin intermediarios | Solo sirve en Windows. Debe tener licencia GPL 2 o posterior. Corre dentro de NVDA: si el reconocimiento de voz se cuelga o se pone lento, puede congelar NVDA, y eso es grave para un ciego. Cada año NVDA cambia su versión de Python y su API, y obliga a actualizar. Hay que meter Vosk y el micrófono dentro de NVDA |
| **2. Extensión de Orca** | Orca acaba de agregar "extensiones de usuario", con comandos y ajustes propios. Acceso directo a los comandos de Orca | Es una función experimental, según la propia documentación de Orca. Cada extensión debe ser aprobada por el usuario (huella SHA256). Solo sirve en Linux con Orca. Tiene el mismo riesgo de congelar el lector |
| **3. Programa independiente** | Un solo programa para Windows y Linux. Funciona sin lector de pantalla. Si falla, el lector sigue funcionando. Es libre de elegir su licencia y sus librerías | No puede ejecutar los comandos internos del lector por sí solo. Necesita un "puente" para hablar por NVDA u Orca |
| **4. Híbrido (recomendado)** | El programa independiente hace lo pesado: escuchar, entender, la IA y las acciones. Además tiene puentes livianos: un complemento muy pequeño de NVDA solo para ejecutar comandos de NVDA, y D-Bus para Orca, que no necesita extensión. Si un puente no está, el asistente sigue funcionando | Hay que mantener dos piezas en Windows: el programa y el complemento |

**Recomendación:** camino 4.

- El núcleo es independiente y liviano.
- En Windows tiene un complemento chico de NVDA, que se comunica con el núcleo por un canal local del equipo, nunca por internet.
- En Linux usa D-Bus de Orca y speech-dispatcher.
- Para quien no usa lector de pantalla, el núcleo habla solo, con SAPI en Windows o speech-dispatcher en Linux.
- La extensión de Orca queda para más adelante, cuando deje de ser experimental.

---

## d. Mejores ideas para reutilizar

1. **Voz con "motores" intercambiables.** NVDA tiene `synthDriverHandler.py`, con un controlador por sintetizador: eSpeak, OneCore y SAPI 5. Orca tiene `speechserver.py` y `speechdispatcherfactory.py`. Nuestra clase Voz debe tener motores: NVDA, Orca, SAPI y speech-dispatcher. Se elige uno automáticamente o en la configuración.
2. **Callar siempre primero.** Los dos interrumpen la voz al apretar una tecla. Nosotros también: al apretar la tecla de hablar y al recibir una orden nueva.
3. **Modos de voz.** NVDA tiene voz completa, solo pitidos, a pedido y apagada (NVDA+S). Copiarlo permite un modo "solo pitidos" para quien prefiere silencio.
4. **Escritorio y portátil.** Los dos tienen dos diseños de teclado. Nosotros: un solo atajo configurable, pero pensado para portátil, ya que tu equipo es portátil.
5. **Apretar dos veces = más detalle.** Es igual en los dos. Lo usamos para la ayuda.
6. **Modo ayuda o aprendizaje.** Es NVDA+1 y Orca+H: cada tecla dice qué hace sin hacerlo. Nosotros: "qué puedo decir" lee la lista de órdenes.
7. **Atajos en un archivo de texto aparte.** NVDA usa `gestures.ini` con prioridad usuario, idioma y código. Nosotros: un `ordenes.ini` con las frases y sus variantes, fácil de editar con el Bloc de notas y traducible.
8. **Configuración con valores por defecto declarados.** NVDA usa `config/configSpec.py` con configobj: cada ajuste tiene tipo, mínimo, máximo y valor por defecto. Si el archivo se daña, vuelve a lo seguro. Lo copiamos con configobj, que es liviano.
9. **Perfiles.** Ambos tienen perfiles, por ejemplo uno por programa. Queda para más adelante.
10. **Inicio automático.**
    - NVDA: `config.setStartAfterLogon` escribe en la clave Run del registro del usuario (HKCU), sin permiso de administrador.
    - Orca: usa un archivo `orca-autostart.desktop` en la carpeta de inicio automático.
    - Haremos exactamente lo mismo en cada sistema.
11. **Modo dormir.** Los dos lo tienen: el lector deja de actuar en un programa. Para nosotros sería "deja de escuchar" en juegos o videollamadas.
12. **Bajar el volumen de lo demás.** NVDA lo hace con `audioDucking.py` mientras habla. Podemos bajar la música mientras el asistente escucha.
13. **Control remoto por D-Bus de Orca.** Es un ejemplo de cómo exponer los comandos a otros programas. Nuestro núcleo puede ofrecer algo parecido para los puentes.
14. **Aprobar extensiones con su huella SHA256 (Orca).** Es una buena idea de seguridad para cuando el asistente tenga complementos o acciones de IA: nada se ejecuta sin aprobación.
15. **Traducciones con gettext (.po).** Los dos lo usan. Así el asistente se traduce sin tocar el código.

---

## e. Propuesta de arquitectura para la versión 0.2

### Qué hará la versión 0.2

- Escuchar mientras se mantiene apretada la tecla de hablar: Control + Alt + Espacio, configurable.
- Un pitido al empezar y otro al terminar.
- Un atajo para cerrar (Control + Alt + Shift + Espacio) y la frase "salir".
- Una ventana de configuración simple, hecha con wxPython, que es accesible con NVDA y Orca.
- Una casilla "Iniciar el asistente al encender el equipo".
- Corre en segundo plano, sin ventana de consola, con un ícono en el área de notificación.

### Partes (archivos)

```
proyecto-asistente/
  asistente/
    __main__.py          Arranque: evita abrir dos copias del asistente a la vez
    nucleo.py            Cola de eventos: une todas las partes
    teclado.py           Atajos globales: detecta cuando se aprieta y se suelta la tecla de hablar
    escuchar.py          Micrófono y Vosk: empezar(), terminar() -> texto
    entender.py          Busca la orden usando ordenes.ini
    actuar.py            Ejecuta la orden según su nivel de permiso
    voz/
      __init__.py        Elige el motor: NVDA, Orca, SAPI o speech-dispatcher
      nvda.py            nvdaControllerClient (Windows)
      sapi.py            Voz de Windows
      orca.py            D-Bus de Orca (Linux, más adelante)
      speechd.py         speech-dispatcher (Linux, más adelante)
    configuracion.py     Lee y guarda config.ini, con valores por defecto declarados
    ventana_config.py    Ventana wxPython
    inicio_automatico.py Registro de Windows (HKCU Run) o archivo .desktop en Linux
  ordenes.ini            Frases y variantes de cada orden
```

### Cómo funciona

1. **Arranque.** Lee la configuración, carga Vosk y dice "Asistente listo". Usa el programa `pythonw` para que no haya ventana de consola.
2. **teclado.py.** Usa un "gancho de teclado" de Windows (SetWindowsHookEx con WH_KEYBOARD_LL, por ctypes, sin librerías extra). Funciona así:
   - Al apretar Control + Alt + Espacio: avisa "empezar", y esa combinación no pasa a otros programas.
   - Al soltar: avisa "terminar".
   - Las demás teclas pasan intactas a NVDA y a los otros programas.
   - NVDA también usa un gancho igual, y pueden convivir.
   - En Linux con Wayland los atajos globales son difíciles; se verá en otra versión. Las opciones son el portal de atajos de escritorio o un atajo del sistema que llame al asistente.
3. **escuchar.py.**
   - Al recibir "empezar": calla al lector, suena el pitido y abre el micrófono.
   - Mientras la tecla siga apretada, entrega audio a Vosk.
   - Al recibir "terminar": cierra el micrófono, pide el resultado final y suena el otro pitido.
   - Ya no depende del silencio, así que se pueden decir frases largas con pausas.
4. **entender.py y actuar.py.** Igual que en la versión 0.1, pero las órdenes se leen de ordenes.ini y cada orden tiene un nivel de permiso:
   - 1: responder.
   - 2: acciones seguras.
   - 3: acciones que cambian cosas. Pregunta "¿Lo hago?".
   - 4: acciones delicadas.
5. **voz.** Elige el motor automáticamente: si NVDA está abierto usa NVDA, y si no, SAPI. En Linux será Orca o speech-dispatcher.
6. **Hilos:**
   - El hilo principal es el de wxPython: la ventana y el ícono.
   - Otro hilo para el gancho de teclado.
   - Otro para el micrófono y Vosk.
   - Se comunican con una cola (`queue.Queue`) y `wx.CallAfter`, así nada se congela.

### Ventana de configuración (wxPython, accesible)

Es un solo diálogo con controles estándar de wxPython, que NVDA y Orca leen bien. Cada control tiene su etiqueta de texto justo antes, para que el lector la anuncie.

- **Tecla para hablar:** cuadro combinado con opciones ya probadas, por ejemplo "Control + Alt + Espacio".
- **Voz:** cuadro combinado con "Automática (NVDA si está abierto)", "NVDA" y "Voz de Windows".
- **Micrófono:** cuadro combinado con los micrófonos encontrados.
- **Pitidos al escuchar:** casilla.
- **Iniciar el asistente al encender el equipo:** casilla.
- **Botones:** Aceptar, Cancelar y "Probar voz".

Reglas de accesibilidad:

- Solo controles estándar, nada dibujado a mano.
- Orden lógico del tabulador.
- Teclas rápidas con Alt para cada control.
- Escape cancela.
- Al abrir, el foco queda en el primer control.

### Inicio automático

- **Windows:** valor "Asistente" en `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, apuntando a `pythonw.exe -m asistente`. No pide permiso de administrador; es lo mismo que hace NVDA.
- **Linux:** archivo `~/.config/autostart/asistente.desktop`, como hace Orca.

### Librerías nuevas para la versión 0.2

| Librería | Para qué | Licencia |
|---|---|---|
| wxPython | La ventana de configuración y el ícono | wxWindows Library Licence |
| configobj | La configuración con valores por defecto | BSD |

El gancho de teclado se hace con ctypes, que viene con Python, para no sumar peso.

### Siguiente paso sugerido

1. Instalar wxPython y configobj en el entorno virtual.
2. Separar asistente.py en las partes de arriba.
3. Agregar primero la tecla mantenida para hablar, y después la ventana de configuración y el inicio automático.
4. Probar en tu equipo que Control + Alt + Espacio no choque con nada.
