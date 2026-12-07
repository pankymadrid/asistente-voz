# Audios del canto ("canta una canción")

Cuando le piden al asistente que cante, sigue este ciclo:

1. Dice que no es muy bueno cantando y que no insistan.
2. Si insisten: "Ya, no insistas más, por favor".
3. Si insisten otra vez: toca `canto-3.wav`.
4. Si insisten otra vez: toca `canto-4.wav`.
5. Dice que no se sabe más, y el ciclo vuelve a empezar.

## Los archivos actuales son PROVISORIOS

`canto-3.wav` y `canto-4.wav` son melodías cortas y originales, generadas con
Python (`generar_canto()` en `asistente/sonidos.py`), solo para marcar el lugar.

- **canto-3.wav:** la idea es un fragmento "muy afinado" al estilo de Elvis
  Presley. No se incluye la grabación original: no existe una duración "segura"
  que evite los derechos de autor. Panky grabará un fragmento original (por
  ejemplo, su imitación).
- **canto-4.wav:** "Llega el verano...", canción viral chilena, grabada por
  Panky. El programa no incluye la letra escrita.

## Cómo reemplazarlos

Graba el audio, guárdalo como WAV (PCM, mono o estéreo) y ponlo en esta carpeta
con el mismo nombre. El asistente no pisa los archivos que ya existen.
