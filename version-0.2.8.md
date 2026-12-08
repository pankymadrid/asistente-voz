# Versión 0.2.8: consola, autocorrector, sonidos, última acción y diseño para baja visión

Fecha: 8 de diciembre de 2026. Pedido en orden.txt.

## Qué hay de nuevo

1. **Arreglo: Kuruf se cerraba al cambiar el micrófono.** Una prueba del micrófono quedaba pendiente
   y corría con la ventana de configuración ya cerrada (Windows cerraba Kuruf con el código 0xc0000374).
   Ahora la ventana detiene todo antes de cerrarse. Si el micrófono nuevo no funciona, Kuruf vuelve al
   anterior y dice "No pude usar ese micrófono; sigo con el anterior". Nuevo `proteccion.py`: ningún error
   cierra Kuruf; se anota en el registro y se dice "Ocurrió un error, pero sigo funcionando".
2. **Sin "anclar a la barra de tareas"** en el instalador. Quedan las casillas de Escritorio y menú Inicio.
3. **Descripción de cada opción** de la configuración (también la avanzada), en español e inglés. NVDA la
   lee después del nombre. Sin lector de pantalla, Kuruf la dice (se puede apagar).
4. **Consola nueva (Control derecho + F12):** se cierra sola después de Enter, salvo con la casilla
   "Mantener abierta" (se recuerda). Escape cierra. Flecha arriba y flecha abajo recorren el historial
   (guardado en la carpeta de datos). Tab completa y Shift + Tab vuelve. Entiende órdenes sin tildes, con
   mayúsculas y con errores pequeños ("qe ora es"). Si no entiende, dice "¿Quisiste decir...?" o qué palabra
   parece mal escrita. Lee cada palabra al terminarla, salvo que NVDA ya lo haga (Decir palabras escritas).
5. **Autocorrector, como el del celular:** dice "corregido: X" con un clic suave; Retroceso lo deshace;
   Control derecho + flecha abajo da otras sugerencias y Enter elige una. Usa el diccionario de español de
   Hunspell (el de LibreOffice, 574.385 formas, unos 4,5 MB) más las órdenes, los programas y las palabras
   propias ("agrega la palabra Kuruf"). Viene activado.
6. **Releer el dictado:** con NVDA se explican Bloq Mayús + flecha arriba (la línea) y Bloq Mayús + Shift +
   flecha arriba (la selección). Sin lector de pantalla, Control derecho + L.
7. **¿Qué fue lo último?** Di "qué hiciste" o aprieta Control derecho + U; otra vez, lo anterior. Guarda las
   últimas 10 acciones, solo en memoria.
8. **Sonidos identificables** (CC0, generados con Python): suben al empezar o abrir, bajan al terminar o
   cerrar, dos notas alegres son éxito, una nota grave es error y un clic suave es un cambio pequeño. Los
   chasquidos siguen siendo los de siempre; los avisos nuevos usan los identificables. Lista en la
   configuración y orden "enséñame los sonidos". Tabla en sonidos.md.
9. **Diseño para baja visión:** fondo morado oscuro, letras blancas, bordes blancos y foco amarillo grueso;
   letra de 24 puntos (configurable). Contraste de 7 a 1 o más. Con el contraste alto de Windows se usan
   los colores de Windows. Las opciones de color anteriores siguen.
10. **Ícono nuevo:** K blanca gruesa sobre morado oscuro con borde claro.
11. **Micrófonos y salidas con número y nombre simple:** "cambia al micrófono 2", "usa la salida 1",
    "nombre completo del 2", "llama mi micrófono al micrófono 2". Al probar el micrófono, si hay eco o ruido,
    recomienda audífonos u otro micrófono.
12. **Instalador inteligente:** si Kuruf ya está instalado lo dice: misma versión, Reparar o Salir; versión
    antigua, "Actualizar a la versión 0.2.8" conservando los datos; versión más nueva, avisa y por defecto
    sale. Estilo oscuro con letra más grande.
13. **Actualizaciones:** sección nueva en la configuración y orden "busca actualizaciones". Busca en las
    Releases de GitHub (las de prueba solo si se marca). Dice un resumen y pregunta "¿Actualizo ahora?";
    avisa cada 25 %. Revisa el tamaño, la suma SHA-256 de SHA256SUMS.txt y la firma Ed25519 del proyecto
    (clave distinta de la de las donaciones). Instala en silencio conservando los datos y vuelve a abrir
    Kuruf. Pregunta antes de reiniciar el equipo. Portable: descarga el zip al lado sin borrar "datos".
    Linux: instala el .deb con pkexec.

## Decisiones seguras (Panky no respondió)

- La búsqueda automática de actualizaciones viene **apagada**: Kuruf no se conecta a internet si no se pide.
- El instalador usa letra de 14 puntos, no 24: con 24 el asistente no cabe en una pantalla de 1920 x 1080
  al 125 % y se cortarían los botones. Lo que se dice en voz alta no cambia.
- El instalador de Linux corre en una terminal: se le ponen colores oscuros y se explica Control + Shift +
  más para agrandar la letra.

## Para publicar una Release (desde 0.2.8)

1. Copiar a una carpeta el instalador, el zip portable y el .deb.
2. `.venv\Scripts\python.exe herramientas\firmar_release.py firmar CARPETA`: crea SHA256SUMS.txt y
   SHA256SUMS.txt.sig.
3. Subir los cinco archivos a la Release. Sin SHA256SUMS.txt y su firma, Kuruf no instala la actualización.
   La clave privada está en claves-privadas (fuera de git): no se comparte.

## Pruebas

- pruebas\test_version_028.py (micrófono, protección, sin anclar) y pruebas\test_version_028_novedades.py
  (autocorrector, órdenes escritas, historial, última acción, nombres de dispositivos, actualizaciones con
  firma buena y mala, sonidos, contraste, atajos sin choques, textos e instalador).
