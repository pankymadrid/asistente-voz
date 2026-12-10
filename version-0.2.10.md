# Versión 0.2.10: micrófono general, bajar volumen, lugares del sistema, diálogos y ahorro

Fecha: 10 de diciembre de 2026. Pedido en orden.txt.

## Novedades

1. **Micrófono general.** Control derecho + M (y con Shift, el anterior) ahora también cambia el
   micrófono predeterminado de Windows, en sus tres usos (consola, multimedia y comunicaciones), igual que
   Control derecho + F9 con la salida. Si Windows no lo deja, Kuruf se queda con el micrófono elegido y
   avisa ("Windows no lo dejó cambiar..."); nunca salta solo a otro. En Linux usa pactl y, si no está,
   wpctl (PipeWire). La ayuda y el tutorial avisan que los programas que tienen un dispositivo fijo en su
   propia configuración (NVDA, Zoom, OBS) siguen usando el suyo.
2. **Bajar el volumen mientras Kuruf escucha** (nuevo `atenuar.py`). Al hablar con la tecla, al dictar
   (Control derecho + Barra espaciadora) y al probar el micrófono, los otros programas que suenan bajan al
   20 % de su volumen y vuelven al terminar. Nunca se bajan NVDA, el Narrador, Orca, speech-dispatcher ni
   Kuruf. Windows: volumen de cada programa (sesiones de audio). Linux: pactl. Se puede apagar y elegir
   cuánto baja (10 a 50 %) en la configuración, en "Sonido". Protección: lo bajado queda anotado en
   `volumenes_bajados.json`; si Kuruf se cierra o se cae escuchando, al cerrar o al volver a abrir
   devuelve los volúmenes. Además, si la escucha no termina en 90 segundos, los devuelve solo. Si la
   persona cambió un volumen a mano mientras hablaba, ese no se toca.
3. **Lugares del sistema** (nuevos `lugares.py` y `lugares.ini`). Con "abre", "abrir", "ir a", "ve a",
   "muéstrame": menú inicio, mostrar el escritorio, panel de control, configuración de Windows, explorador,
   este equipo, documentos, descargas, imágenes, música, videos, carpeta escritorio, papelera, administrador
   de tareas, centro de notificaciones, y la configuración de sonido, red y wifi, Bluetooth, pantalla,
   accesibilidad, impresoras, fecha y hora, programas instalados, actualizaciones de Windows, información
   del sistema, símbolo del sistema y PowerShell (siempre normales, nunca como administrador).
   `lugares.ini` dice qué abre cada uno en Windows, Cinnamon y XFCE; se puede editar con el Bloc de notas.
   Si en Linux no hay lo mismo, Kuruf lo dice y abre lo más parecido (por ejemplo: "En Linux no hay panel
   de control; abro la configuración del sistema"). Si falta un programa, dice cuál instalar.
   "Qué lugares puedo abrir" los nombra todos. Las carpetas personales siguen pidiendo permiso como antes.
4. **Diálogos y botones** (nuevo `dialogos.py`). "Acepta", "sí", "no", "cancela", "cierra el diálogo",
   "haz clic en [botón]" y "qué botones hay". Windows: UI Automation; Linux: AT-SPI. En navegadores también
   lee botones y enlaces; si varios se llaman igual, los numera y pregunta cuál ("haz clic en el 2").
   Seguridad:
   - Los botones de pagar, comprar, borrar, enviar, aceptar términos o permisos de administrador no se
     aprietan sin preguntar en voz alta y esperar Control derecho + Enter. Escribir "sí" no sirve.
   - Si la ventana cambió mientras preguntaba, no aprieta nada.
   - Nunca escribe contraseñas ni ningún texto en las ventanas.
   - Si Kuruf estaba preguntando algo, "sí" responde a Kuruf, no al diálogo.
   - "No", "cancela" y "acepta" solo funcionan como orden completa: dentro de otra frase no aprietan nada.
   - Liviano: solo revisa la ventana del frente y solo cuando se da la orden.
5. **Ahorro de recursos** (medido con el nuevo `herramientas/medir_recursos.py`):
   - El reconocimiento de voz (Vosk) se carga al hablar por primera vez y se descarga tras 5 minutos sin
     uso (1 minuto en modo liviano). Lo que se dice mientras carga no se pierde.
   - Nueva opción "Mantener el reconocimiento cargado para responder más rápido".
   - Nuevo **modo liviano**: apaga el eco de palabras de la consola, los medidores de la configuración, los
     sonidos de trabajo (abrir y cerrar ventanas, buscar) y las conexiones a internet. Revisa el tema del
     ícono cada 15 segundos en vez de cada 3, y suelta el autocorrector al cerrar la consola.
   - La agenda ya no se vuelve a leer del disco cada 20 segundos si no cambió.
   - Orca se busca en /proc en vez de lanzar pgrep.
6. **Preparado para Kuruf Agent** (nuevo `conector.py`): una interfaz interna pequeña para un futuro
   programa con IA local. Ver arquitectura.md, con la nota de la licencia GPL.

## Medición: antes y después

Medido en este computador, sin la tecla, la voz ni los sonidos, 20 segundos después de arrancar:

| | Antes (0.2.9) | Después (0.2.10) | Modo liviano | Reconocimiento siempre cargado |
|---|---|---|---|---|
| Memoria en reposo | 147 MB | 42 MB | 41 MB | 147 MB |
| Memoria privada en reposo | 776 MB | 26 MB | 25 MB | 519 MB |
| Memoria escuchando | 162 MB | 163 MB | 164 MB | 163 MB |
| Procesador en reposo | 0 % | 0,3 % | 0,3 % | 0 % |
| Arranque | 3,4 s | 1,9 s | 1,6 s | 2,9 s |
| Carga del reconocimiento al hablar | no aplica | 1,2 s | 1,2 s | no aplica |

La meta de menos de 100 MB en reposo se cumple. Los tamaños de los paquetes están en la sección "Paquetes".
El 0,3 % de procesador son 94 milisegundos en 30 segundos (revisiones del ícono y de la agenda).

## Paquetes

| Paquete | 0.2.9 | 0.2.10 |
|---|---|---|
| Instalador de Windows | 171 MB | 171 MB |
| Portable (zip) | 201 MB | 201 MB |
| Paquete .deb | 76,4 MB | 76,3 MB |

El tamaño casi no cambia: lo que pesa es el modelo de voz, Python y NVDA. El ahorro está en la memoria.
El .deb ahora acepta wpctl (wireplumber) en vez de pactl.

## Pruebas

- Nuevas en `pruebas/test_version_0210.py`. Las de verdad usan solo cosas propias: los botones se aprietan
  con UI Automation en una ventana de prueba propia que se abre sin quitar el foco (`pruebas/ventana_botones.py`),
  y el volumen se baja solo a un proceso de prueba que toca silencio. El reconocimiento se prueba con una
  frase dicha por la voz de Windows y grabada en un archivo.
- La prueba de la consola con teclas de verdad (0.2.9) ahora revisa que la consola de prueba siga al frente
  y con el foco **antes de cada tecla**, también antes de Enter.

## Sin probar

- Todo lo de Linux (wpctl, pactl, AT-SPI, lugares en Cinnamon y XFCE).
- Bajar el volumen con música real sonando y escucharlo.
- Apretar botones de verdad en un navegador (leerlos sí se probó en Chrome).
