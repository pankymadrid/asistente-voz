# Versión 0.2.5: nombre provisorio "Kuruf" e ícono

Fecha: 7 de diciembre de 2026. Pedido en orden.txt.

## Qué hay de nuevo

1. **Nombre provisorio: Kuruf** (K-u-r-u-f, sin diéresis).
   - Viene del mapudungun "kürüf", viento; "kürüf ñi zugun" es "la voz o el habla del viento".
   - **Nota de respeto:** el nombre viene de la lengua mapuche y se consultará con organizaciones mapuche antes de
     usarlo como nombre definitivo (anotado en LEEME.md y CREDITOS.md).
   - Cambia el nombre visible en todo: ventanas, voz ("Kuruf listo", saludo, tutorial, ayuda, consola, "¿Seguro?",
     desinstalar), instalador, desinstalador, accesos directos, menú Inicio, ícono de la bandeja, LEEME,
     textos_es.ini y textos_en.ini, PERMISOS.txt, PRIVACIDAD.md (versión 1.1, solo cambia el nombre) y los
     LEEME.txt de la versión portable y de Linux. En inglés también "Kuruf".
   - Archivos: Kuruf.exe y Kuruf-texto.exe; Kuruf-0.2.5-instalador.exe; Kuruf-0.2.5-portable (carpeta y .zip);
     kuruf_0.2.5-1_amd64.deb (paquete "kuruf", comandos kuruf y kuruf-texto).
   - El repositorio de GitHub no cambió de nombre y no se hizo push.

2. **Datos del usuario:** `%APPDATA%\Kuruf` (Linux: `~/.config/kuruf`). La primera vez que se abre, si existe la
   carpeta vieja `%APPDATA%\AsistenteVoz`, Kuruf copia su contenido a la nueva. **No borra la carpeta vieja**: queda
   para que Punky decida. Deja la marca `migrado-desde-AsistenteVoz.txt` para copiar una sola vez, y no pisa lo que
   el instalador acaba de dejar (idioma.txt, instalacion.txt).

3. **Instalador de Inno Setup:**
   - Mismo AppId que antes: instalar Kuruf encima del "Asistente de voz" lo actualiza (misma carpeta, un solo
     programa en "Aplicaciones instaladas").
   - Al actualizar quita AsistenteVoz.exe, AsistenteVoz-texto.exe y los accesos directos viejos "Asistente de voz",
     que apuntarían a un programa que ya no se usa. Los datos no se tocan.
   - Inicio automático: si estaba la entrada vieja "AsistenteVozAccesible" en HKCU\...\Run, la borra y crea
     "Kuruf" apuntando a Kuruf.exe. Kuruf también la limpia al iniciar y al guardar la configuración. Así no
     queda duplicada. El desinstalador borra las dos.
   - Avisa si está abierto Kuruf o la versión vieja (AppMutex con los dos nombres).

4. **Orden de voz nueva:** "cómo te llamas", "quién eres", "cuál es tu nombre" (en inglés "what is your name",
   "who are you"). Responde: "Me llamo Kuruf, que viene de kürüf, viento en mapudungun, la lengua mapuche. Es un
   nombre provisorio." También se agregaron "cierra kuruf" y "adiós kuruf" (siguen "cierra el asistente" y las demás).

5. **Ícono: una letra K.**
   - Dibujada con figuras geométricas por herramientas\crear_iconos.py, sin fuentes tipográficas. Licencia **CC0**.
   - PNG originales en la carpeta iconos: K negra y K blanca sobre transparente (256 px), y la K negra con borde
     blanco fino en 16, 20, 24, 32, 48, 64, 128 y 256 px.
   - kuruf.ico (K negra con borde blanco, 8 tamaños): Kuruf.exe, instalador y accesos directos.
   - Bandeja: K blanca con tema oscuro o alto contraste, K negra con tema claro (lee SystemUsesLightTheme y el
     contraste alto). Revisa cada 3 segundos: cambia sola si se cambia el tema.
   - Linux: el .deb instala el ícono en /usr/share/icons/hicolor (16 a 256 px) y el .desktop usa Icon=kuruf.

6. **Un solo archivo que se instala con doble clic, también en un equipo limpio.**
   - Se buscaron rutas fijas a este computador (C:\Users\felip, .venv, carpetas de construcción): no hay ninguna
     en el programa ni en el instalador (hay una prueba automática que lo revisa).
   - Visual C++: se revisaron todas las DLL que pide el programa armado. vcruntime140.dll, vcruntime140_1.dll y
     msvcp140.dll ya van dentro. La única que faltaba era mfc140u.dll, pedida solo por win32ui.pyd (pywin32), que
     Kuruf no usa: se sacó del programa. **No hace falta el Visual C++ Redistributable.**
   - Compresión: Compression=lzma2/ultra64 (antes lzma2/max) y SolidCompression=yes.

## Tamaños

| Archivo | 0.2.4 | 0.2.5 |
|---|---|---|
| Instalador de Windows | 168,6 MB | 167,6 MB |
| Portable .zip | 197,9 MB | 197,7 MB |
| Paquete .deb | 72,0 MB | 72,1 MB |

La mejora de compresión es chica (casi todo el peso son los modelos de voz y NVDA, que ya vienen comprimidos).

## Decisiones seguras

- **Íconos sin Pillow:** no se permitió instalar Pillow en el entorno del proyecto, así que los íconos se hacen
  solo con numpy (ya estaba) y Python. El resultado es el mismo pedido: K gruesa, PNG transparentes y .ico.
- Las claves de IA guardadas en el Administrador de credenciales siguen con el prefijo "AsistenteVoz", para no
  perder las que ya estaban guardadas.
- Al actualizar, el programa queda en la misma carpeta de antes (por ejemplo "...\Programs\Asistente de voz"):
  así lo hace Inno Setup con el mismo AppId. Las instalaciones nuevas van en "...\Programs\Kuruf".
- La versión portable no copia nada desde %APPDATA% (sigue sin tocar el computador).
- El paquete de Python sigue llamándose "asistente" y la carpeta del proyecto "proyecto-asistente".
- El ícono viejo empaquetar\asistente.ico no se borró (ya no se usa).

## Pendiente

- Consultar el nombre con organizaciones mapuche antes de que sea definitivo.
- Cambiar el nombre del repositorio de GitHub y hacer push (cuando Punky diga).
- Borrar a mano, si Punky quiere: la carpeta vieja %APPDATA%\AsistenteVoz, la carpeta "Asistente para probar" del
  Escritorio y la carpeta de prueba de la portable.
- Probar en un Windows 11 y en un Windows 10 limpios, y el .deb en Debian 13 (no se pudo desde aquí).
