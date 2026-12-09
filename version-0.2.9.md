# Versión 0.2.9: consola, foco de ventanas y certificados

Fecha: 9 de diciembre de 2026. Pedido en orden.txt.

## Novedades

1. **Arreglo: la consola no ejecutaba las órdenes.** La causa no era la consola: en la 0.2.8 el
   registro de fallas (faulthandler) revisaba todos los hilos ante un aviso inocente de Windows
   (código 0x8001010d, que aparece cuando NVDA pregunta por una ventana nueva). Al abrir la consola,
   el autocorrector estaba cargando en otro hilo, y esa revisión provocaba un "access violation" que
   cerraba Kuruf en silencio: la orden escrita ya no llegaba a nadie. Se ve en fallas.log del 9 de
   diciembre a las 00:31 y 00:38. Ahora, en Windows, solo se revisa el hilo de la falla
   (`proteccion.TODOS_LOS_HILOS`). Además, Enter envía la orden aunque el foco esté en "Mantener
   abierta" o en las respuestas, y cada envío queda anotado en asistente.log ("Consola: envío ...").
2. **Las ventanas de Kuruf se abren al frente con cualquier programa abierto** (consola, configuración,
   tutorial, ayuda, "¿Seguro?", donaciones). Nuevo `foco.py`: prueba SetForegroundWindow; si Windows no
   lo deja, une la entrada con la ventana del frente (AttachThreadInput); si tampoco, simula la tecla
   Alt mientras cambia la ventana (el Alt se suelta ya con Kuruf adelante, así no abre el menú del otro
   programa). Si aun así no queda adelante, reintenta tres veces. El foco del teclado queda en la casilla
   de la consola. El resultado queda en el registro ("Ventana al frente: ...").
3. **Gancho del teclado más firme:** al recibir un atajo, Kuruf pasa su permiso de poner ventanas
   adelante (AllowSetForegroundWindow). El gancho solo anota la tecla (el trabajo lo hace otro hilo) y se
   vuelve a instalar cada minuto, por si Windows lo quitó, sin dejar ningún momento sin gancho. El
   programa del frente no puede quitarle Control derecho + F12 a Kuruf: el gancho la recibe antes.
   Si el programa del frente corre como administrador, Windows no le entrega sus teclas a Kuruf: se
   explica en la ayuda y en el LEEME.
4. **Certificados en todas las conexiones:** nuevo `red.py`. Wikipedia, diccionario, clima, monedas,
   noticias, radios, podcasts, farmacias y actualizaciones usan los certificados de Windows más los de
   certifi, siempre revisando el certificado y el nombre del sitio (incluye el arreglo del commit
   b7e8826, que era solo para las actualizaciones).
5. **El instalador ya no pregunta el idioma al actualizar:** usa el de Kuruf (config.ini) o el del
   instalador anterior.
6. **El instalador cierra Kuruf solo:** si Kuruf está abierto, lo dice en voz alta ("Kuruf está abierto:
   lo cierro para actualizarlo y lo vuelvo a abrir al terminar"), lo cierra como lo hace Windows al
   apagar (Kuruf se despide y se cierra bien) y lo abre de nuevo al terminar. Si hay otros programas
   usando archivos, la pantalla de "cerrar aplicaciones" sigue como antes.
7. **Cambio rápido de micrófono:** Control derecho + M pasa al siguiente micrófono de la lista numerada
   (la misma de "qué micrófonos hay") y dice, por ejemplo, "Micrófono 2, micrófono USB"; Control derecho +
   Shift + M vuelve al anterior. Al llegar al último, vuelve al primero. Cambia el micrófono de Kuruf (el
   de Windows no se toca) y queda guardado. Sin confirmación. Si no funciona o no capta ningún sonido, se
   queda en ese y dice "Micrófono 2 no funciona; aprieta Control derecho más M para probar el siguiente":
   nunca salta solo. Sin micrófonos, lo dice una vez y no hace nada más.
8. **Cambio rápido de salida de sonido:** Control derecho + F9 pasa a la siguiente salida (parlantes,
   audífonos, televisor, Bluetooth) y cambia la predeterminada de Windows; Control derecho + Shift + F9,
   la anterior. Mismas reglas. Windows 10 no trae un atajo para esto. No se usa la S porque Control + S es
   guardar. La voz de NVDA puede seguir saliendo por la salida elegida en NVDA (dicho en la ayuda).
9. **Sonido nuevo "cambio de dispositivo":** un clic y dos notas que se alternan (CC0, ver sonidos.md).
10. Los dos atajos nuevos están en la ayuda (Control derecho + R), en el tutorial, en la ventana de atajos
    (se pueden cambiar) y en inglés.

## Pruebas

- 41 pruebas nuevas en `pruebas/test_version_029.py`, entre ellas escribir con teclas de verdad en la
  ventana de la consola y apretar Enter y Control + Enter. En total, 415 pruebas.
- Pruebas reales en este equipo: con el Bloc de notas, Brave y una PowerShell al frente, la consola y la
  configuración quedaron adelante y con el foco del teclado (desde segundo plano, sin ningún permiso de
  teclado, que es el caso más difícil).
- Internet de verdad: "qué es la fotosíntesis", "qué significa zapallo", el clima, las farmacias de turno
  y la lista de versiones de GitHub funcionaron con el certificado. mindicador.cl (monedas) tardó más de
  25 segundos en responder ese día: es lentitud del servicio, no del certificado.

## Cómo actualizar

Desde la 0.2.8: "Buscar actualizaciones ahora" en la configuración, marcando "Incluir versiones de
prueba". En algunos equipos esa búsqueda de la 0.2.8 falla por el certificado: en ese caso, descarga
`Kuruf-0.2.9-instalador.exe` y ábrelo encima; conserva la configuración y los datos.
