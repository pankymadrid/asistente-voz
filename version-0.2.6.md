# Versión 0.2.6: dictado en casillas, búsqueda de archivos, internet y Wikipedia

Fecha: 8 de diciembre de 2026. Pedido en orden.txt.

## Qué hay de nuevo

1. **Dictar en una casilla de texto: Control derecho + Barra espaciadora.**
   - Se mantiene apretado mientras se habla; al soltar, Kuruf repite lo entendido y pregunta. Control derecho +
     Enter lo escribe; Control derecho + Escape lo cancela. Escape mientras se dicta también cancela.
   - En la configuración hay una casilla "Escribir el dictado sin preguntar". El atajo se puede cambiar en la
     pestaña de atajos (letra, número, F1 a F12 o barra espaciadora, o desactivado).
   - Si el foco no es una casilla de texto, dice "Aquí no se puede escribir." Se revisa con UI Automation en
     Windows y con AT-SPI en Linux. Si no se puede saber (por ejemplo, un programa sin accesibilidad), deja dictar.
   - Palabras de dictado: punto, coma, punto y coma, dos puntos, punto y aparte, nueva línea, nuevo párrafo y
     "borra la última palabra". Después de un punto, la letra siguiente va en mayúscula.
   - Si el segundo dictado va a la misma ventana (en menos de 10 minutos), se separa con un espacio. Si la ventana
     cambió antes de confirmar, no escribe y avisa.

2. **Buscar archivos.** "busca el archivo presupuesto", "busca mis fotos de diciembre", "busca documentos que
   digan manifiesto".
   - Usa el índice de Windows Search (muy rápido), solo en las carpetas permitidas: Documentos, Escritorio,
     Descargas, Imágenes, Música y Videos. La primera vez pide el permiso para las carpetas personales.
   - Dice cuántos encontró y los tres primeros (nombre, carpeta y fecha). Después: "lee más resultados",
     "abre el primero", "abre el número dos", "abre el último", "muéstralos en el Explorador".
   - Si Windows Search no está, busca de forma simple, solo por nombre, con un límite de 8 segundos, y lo dice.
   - En Linux usa plocate o locate, o tracker3 para "que digan". **Sin probar en Linux.**

3. **Buscar en internet.** "busca en internet recetas de humitas", "googlea...", "busca en YouTube...". Abre el
   navegador predeterminado. El buscador se elige en la configuración: Google (predeterminado), DuckDuckGo, Bing,
   YouTube o Wikipedia.

4. **Wikipedia.** "qué es la fotosíntesis", "quién fue Violeta Parra", "explícame la Revolución Francesa".
   - Responde "Según Wikipedia: ..." con el resumen en español. "lee más" sigue leyendo de a 700 letras;
     "abre en el navegador" abre el artículo.
   - "qué es" con una sola palabra que no está en Wikipedia usa el diccionario. "qué significa" sigue siempre con
     el diccionario (Wikcionario).

5. **Información del archivo marcado** en el Explorador o en el escritorio, o de un resultado de búsqueda:
   "dime la ruta", "en qué carpeta está", "abre la carpeta", "qué tamaño tiene", "qué formato es",
   "cuándo se modificó", "copia la ruta", y con número: "qué tamaño tiene el número dos".
   También "dónde está instalado Brave" (busca en el registro, el menú Inicio y Program Files).

6. **Sistema:**
   - Redes: "a qué red estoy conectado", "hay internet", "lista las redes wifi", "conéctate a MiCasa" (solo redes
     ya guardadas, y pregunta antes; para una red nueva abre la configuración de Wi-Fi de Windows).
   - Bluetooth: "está encendido el bluetooth", "enciende el bluetooth", "apaga el bluetooth" (pregunta antes),
     "qué dispositivos bluetooth están conectados".
   - Sonido: "qué salida de sonido estoy usando", "cambia la salida a audífonos" (o "a la tele", "a los
     parlantes"), "silencia el sonido" (espera 5 segundos para que alcances a escuchar el aviso), "activa el
     sonido", "volumen actual".
   - Micrófonos: "qué micrófono estoy usando", "lista los micrófonos", "cambia al micrófono ...",
     "silencia el micrófono" (pregunta antes), "activa el micrófono", "prueba el micrófono".
   - **Seguridad al cambiar la salida de sonido o el micrófono:** primero pregunta. Después de cambiar dice
     "Si me escuchas, aprieta Control derecho más Enter". Si en 15 segundos no se confirma, o se cancela, vuelve
     al dispositivo anterior. Así nunca te quedas sin escuchar.

7. **Configuración avanzada** (botón en la configuración o la orden "configuración avanzada"). **Todas las
   conexiones vienen apagadas.**

   | Conexión | Estado en 0.2.6 | Fuente |
   |---|---|---|
   | Clima ("qué tiempo hace", "clima en Valparaíso") | Funciona | Open-Meteo, sin clave |
   | Calidad del aire y UV | Funciona | Open-Meteo, sin clave |
   | Monedas (dólar, euro, UF, UTM) | Funciona | mindicador.cl, sin clave |
   | Noticias | Funciona | Una dirección RSS que eliges (vacía por defecto) |
   | Podcasts | Funciona | Una dirección RSS que eliges |
   | Radios ("pon radio Bío-Bío") | Funciona | radio-browser.info, sin clave |
   | Farmacias de turno | Funciona | MINSAL (midas.minsal.cl), sin clave |
   | Bolsa, sismos, transporte Red, deportes, traductor, correo | **Solo preparadas** | Piden su clave o datos; llegarán en otra versión |

   - Las claves y contraseñas se guardan cifradas en el Administrador de credenciales de Windows (en Linux, con el
     llavero del sistema). En la versión portable no se guardan.
   - Sin internet dice "No hay conexión a internet."
   - El tutorial termina recomendando la configuración avanzada.

8. **Ayuda, tutorial y textos en inglés:** la ayuda (Control derecho + R), las recomendaciones y el tutorial
   (ahora de 14 partes) incluyen todo lo nuevo. Todo está también en inglés.

9. **Más liviano:**
   - El diccionario ya no carga sqlite3 ni urllib al iniciar, solo al usarse. Los módulos nuevos se cargan
     recién cuando se usan.
   - La receta de PyInstaller deja fuera setuptools, pip, lib2to3, idlelib, test, pydoc_data, xmlrpc, wx.lib,
     wx.py y wx.tools. Sin UPX (los antivirus lo marcan). Los idiomas de wx ya no iban.
   - El instalador ya usaba lzma2/ultra64 con SolidCompression.
   - Mediciones: ver "Antes y después" al final.

## Decisiones tomadas por seguridad

- Cambiar la salida de sonido o el micrófono pregunta, y vuelve atrás solo a los 15 segundos si no confirmas.
- Silenciar el micrófono y apagar el Bluetooth preguntan antes, y explican cómo volver.
- Conectarse a una red solo con redes ya guardadas: Kuruf no escribe contraseñas de Wi-Fi.
- El correo queda solo preparado (sin IMAP todavía), de solo lectura cuando llegue.
- No se agregó un traductor: no había uno en el programa; queda preparado.

## Qué no se pudo probar

- Linux: dictado con AT-SPI, búsqueda con locate o tracker, redes con nmcli, Bluetooth con bluetoothctl y sonido
  con pactl. Está escrito, pero no se probó en un Debian real.
- mindicador.cl estaba caído al probar (cortaba la conexión); el código está probado con datos de ejemplo.
- Cambiar de verdad la salida de sonido y el micrófono en este equipo: se probó leer, no cambiar, para no dejar a
  Punky sin sonido durante el trabajo.

## Archivos nuevos

asistente/com.py, dictado.py, buscar_archivos.py, internet.py, wikipedia.py, info_archivo.py, sistema.py,
servicios.py, acciones_nuevas.py, ventana_avanzada.py y pruebas/test_version_026.py.

## Antes y después

Medido el 8 de diciembre de 2026 en el mismo equipo, con datos de prueba (no los de Punky).

| Medida | 0.2.5 | 0.2.6 |
|---|---|---|
| Portable: listo para usar (con el disco ya cargado) | 2,4 s | 2,2 a 2,4 s |
| Portable: RAM en reposo (working set) | 155 MB | 148 a 149 MB |
| Código: importar todo | 0,65 s, 37 MB, 228 módulos | 0,52 s, 35 MB, 203 módulos |
| Código: escuchando, con el modelo cargado | 157 MB | 154 MB |
| Instalador | 175.859.799 bytes | 174.700.647 bytes |
| Portable (.zip) | 207.251.909 bytes | 204.833.936 bytes |
| Paquete .deb | 75.596.720 bytes | 75.676.710 bytes (lleva los módulos nuevos) |

La primera vez que se abre con el disco frío tarda más (en 0.2.5 hubo una medición de 57 s y otra de 12,6 s; en
0.2.6, 4,2 s): depende de Windows y del antivirus, no del programa. Lo que más pesa sigue siendo el modelo de voz
(unos 105 MB en memoria) y wxPython; numpy se queda porque lo usa la prueba del micrófono.
