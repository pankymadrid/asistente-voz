# Sonidos de Kuruf (versión 0.2.9)

Kuruf avisa con sonidos cortos, además de la voz. Todos los sonidos identificables los genera
el propio Kuruf con Python (asistente/sonidos.py) y son **CC0 1.0** (dominio público).

## Reglas para reconocerlos

1. Sube: empezar o abrir.
2. Baja: terminar o cerrar.
3. Dos notas alegres: éxito.
4. Una nota grave: error.
5. Un clic suave: un cambio pequeño.

## Chasquidos e identificables juntos

- Los **chasquidos de dedos siguen siendo los sonidos por defecto** de los avisos de siempre
  (empezar, terminar, hecho, pregunta, cancelar, error).
- Los avisos **nuevos** de 0.2.8 (sin internet, abrir y cerrar ventana, dictado, autocorrección,
  búsquedas y agenda) no tenían sonido: ahora suenan con los identificables, aunque uses
  chasquidos. Se apagan en la configuración con la casilla "Sonidos identificables".
- Si en "Sonidos" eliges "Sonidos identificables de Kuruf", **todos** los avisos usan estos sonidos.
- Con "Sin sonidos" no suena ninguno.

## Tabla

| Clave | Cuándo suena | Cómo suena |
|---|---|---|
| empezar | Empieza a escuchar | Un tono corto que sube |
| terminar | Terminó de escuchar | Un tono corto que baja |
| ok | Orden hecha | Dos notas alegres que suben |
| importante | Orden importante hecha | Tres notas alegres que suben |
| pregunta | Pide confirmación | Dos notas, la segunda más alta y larga |
| cancelar | Cancelado | Dos notas suaves que bajan |
| error | Error o no entendió | Una sola nota grave |
| sin_internet | No hay internet | Una nota grave que tiembla |
| abrir_ventana | Se abre una ventana o la consola | Un soplido que sube |
| cerrar_ventana | Se cierra una ventana | Un soplido que baja |
| dictado | Kuruf escribió lo que dictaste | Tres teclazos rápidos |
| autocorreccion | El autocorrector cambió una palabra | Un clic suave |
| busqueda_si | Búsqueda con resultados | Dos campanitas que suben |
| busqueda_no | Búsqueda sin resultados | Una campanita y una nota grave |
| agenda | Aviso de la agenda | Un timbre de dos tonos, largo |
| cambio_dispositivo | Cambiaste de micrófono (Control derecho + M) o de salida de sonido (Control derecho + F9) | Un clic y dos notas que se alternan |

## Cómo aprenderlos

- Di: **enséñame los sonidos**. Kuruf toca cada uno y dice qué significa.
- En la configuración, en la **lista de sonidos**: al moverte con flecha arriba y flecha abajo,
  suena cada uno (sin lector de pantalla, Kuruf dice además qué significa).

Los archivos .wav se crean la primera vez en la carpeta de datos de Kuruf,
en sonidos/identificables.
