# Versión 0.2.11: Linux igual a Windows

Fecha: 14 de diciembre de 2026. Pedido en orden.txt (parte 2).

## Novedades

1. **El teclado funciona en Linux** (`teclado_linux.py`, reescrito). En 0.2.10 Control derecho nunca se
   detectaba: python-xlib entrega el carácter de la tecla, no su nombre, y para Control_R da None. Ahora
   las teclas se traducen por su número (keysym) con una tabla propia. Se escucha con la extensión RECORD
   de X11 (sin grupo input) y, mientras Control derecho está apretado, se toman con XGrabKey solo las
   teclas de los atajos, para que no lleguen al programa del frente, igual que el gancho de Windows.
   Control izquierdo y las teclas de Orca y de Poto (Alt + F4, Shift + Alt + F1, Control + Alt + T) no se
   tocan. Si otro programa ya usa una combinación, se anota en el registro y no se pelea.
2. **Voz como Orca** (`voz.py`). La voz propia en Linux usa speech-dispatcher con la misma voz de Orca
   (Piper, MALE1) y su velocidad: lee `~/.config/poto/voz.conf` de Poto o calcula desde la configuración de
   Orca. Habla con prioridad "important" para que Orca no la pise; un toque de Control derecho la calla.
3. **Textos de Linux.** En Linux, el tutorial, la ayuda y la configuración nombran a Orca en vez de NVDA y
   al sistema en vez de Windows (claves `.linux` en `textos_es.ini` y `textos_en.ini`). Para releer lo
   dictado se explican las teclas de Orca según su distribución (portátil o escritorio).
4. **Escritorio MATE.** `lugares.ini` tiene la columna `mate` (Caja, centro de control de MATE,
   configuración de sonido de MATE, etc.). Las ventanas de Kuruf pasan al frente con wmctrl, y Control
   derecho + Escape sabe si la consola está adelante.
5. **Micrófono y salida.** En Linux, Control derecho + M cambia el micrófono del sistema y Kuruf lo sigue
   (micrófono predeterminado). Los comandos de pactl corren en inglés técnico (LC_ALL=C.UTF-8) para leer
   bien su respuesta. La voz de Orca (procesos sd_ y piper) nunca se baja.
6. **Batería y volumen en Linux** (`/sys/class/power_supply` y `pactl set-sink-volume`).
7. **Lo que todavía no existe en Linux** dice con la voz "Esto todavía no está en Linux." en vez de fallar,
   y queda anotado en el registro.
8. **Una sola copia** también en Linux (candado de archivo), y el inicio automático de la sesión MATE
   espera 5 segundos para que Orca ya esté.
9. **Instalador de doble clic para el pendrive** (`construir_deb.py`, carpeta `pendrive-kuruf`):
   `kuruf_0.2.11_amd64.deb`, `instalar-kuruf.sh`, `instalar-kuruf.desktop` y `LEEME-Kuruf-Linux.txt`.
   Habla cada paso, pide la contraseña una vez, respalda `~/.config/kuruf` antes (nunca lo borra), instala
   dependencias que falten, actualiza si hay versión, deja Kuruf en el inicio de la sesión y lo abre.

## Pruebas

`pruebas/test_version_0211.py`: teclado de Linux con eventos simulados (doble toque, toque simple,
combinaciones, Shift, Enter y Escape al confirmar, barra para dictar, XGrabKey con un servidor falso),
voz, textos, lugares de MATE, batería, aviso de Linux e instalador.
