# Chasquidos de aviso

Estos son los sonidos de aviso por defecto del asistente:

| Archivo | Cuándo suena (por defecto) |
|---|---|
| chasquido-1.wav | Empieza a escuchar; orden simple hecha |
| chasquido-2.wav | Orden importante hecha; pide confirmación |
| chasquido-3.wav | Error, no entendió o canceló |

Las combinaciones se pueden cambiar en la ventana de configuración, con el botón "Combinaciones de chasquidos".

## Los chasquidos actuales son provisorios

Los generó el propio asistente con Python (función `generar_chasquidos` en `asistente/sonidos.py`). Son parte del proyecto, con licencia GPL 2 o posterior.

## Cómo cambiarlos por grabaciones

1. Graba los chasquidos: uno, dos y tres seguidos. Deben ser muy cortos, de menos de un cuarto de segundo cada archivo.
2. Guárdalos en formato WAV, en esta carpeta y con los mismos nombres: chasquido-1.wav, chasquido-2.wav y chasquido-3.wav. Reemplaza los actuales.
3. Reinicia el asistente.

Si se borra alguno de los tres archivos, el asistente vuelve a generar los provisorios.

Licencia de las grabaciones: si son tuyas, decide con qué licencia las compartes (por ejemplo CC0 o GPL 2 o posterior) y anótalo en CREDITOS.md. Si usas grabaciones de otra persona, deben ser CC0 o tener otra licencia libre compatible, con su crédito.
