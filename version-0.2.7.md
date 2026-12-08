# Versión 0.2.7: el desinstalador conserva los datos

Fecha: 8 de diciembre de 2026. Pedido en orden.txt.

## Qué hay de nuevo

1. **Corrección urgente del desinstalador de Windows.**
   - El error: al desinstalar en modo silencioso (`unins000.exe /VERYSILENT /SUPPRESSMSGBOXES`), Inno Setup
     contestaba solo la pregunta "¿Quieres borrar también tus datos personales?" y se borraba `%APPDATA%\Kuruf`
     (antes `%APPDATA%\AsistenteVoz`), aunque la pregunta tenía "No" elegido. Pasó el 7 de diciembre al
     desinstalar la 0.2.2.
   - La corrección (empaquetar\instalador.iss, `CurUninstallStepChanged`): si el desinstalador corre en silencio
     (`UninstallSilent`), **sale antes de preguntar y nunca borra los datos**. Solo se borran si la persona elige
     "Sí" en la pregunta del desinstalador normal, que empieza en "No".
   - La pregunta ahora se dice en voz alta con la voz de Windows, con las teclas: "Para conservar tus datos,
     aprieta Enter o la letra N. Para borrarlos, aprieta la letra S." Si NVDA está funcionando, no se habla
     encima: NVDA ya lee la ventana.
   - La carpeta vieja `%APPDATA%\AsistenteVoz` nunca se borra.
   - **Otro error encontrado al probar:** la instalación silenciosa (`/VERYSILENT`) nunca terminaba: el aviso
     "marca la casilla Acepto la licencia" quedaba esperando en una ventana oculta. Ahora, en silencio, no se
     revisan las casillas ni se abre NVDA ni el Narrador (`NextButtonClick` sale si `WizardSilent`).

2. **Versión portable:** ya estaba bien y se agregaron pruebas. El botón "Desinstalar" pregunta dos veces y la
   pregunta de borrar la carpeta "datos" empieza en "No"; Escape también es "No".

3. **Paquete de Linux:** `sudo apt remove kuruf` y `sudo apt purge kuruf` dejan `~/.config/kuruf` intacta (el
   paquete no tiene postrm y dpkg nunca borra archivos de las carpetas personales). El LEEME.txt explica cómo
   borrarla a mano si se quiere.

4. **Instalador de Linux que habla desde el primer doble clic** (instalar-asistente.sh, dentro de
   empaquetar\construir_deb.py):
   - Prueba las voces en orden: spd-say, espeak-ng y espeak, y se queda con la que funcione.
   - Si no funciona ninguna, avisa con tres pitidos (sonido del sistema con paplay o canberra-gtk-play, o el
     timbre de la terminal) y sigue pitando en cada mensaje.
   - Anota todo en `~/kuruf-instalador.log`: qué dijo, qué voz usó y cómo terminó apt.
   - Si el doble clic no funciona (pendrive FAT32, exFAT o NTFS sin permiso de ejecución): Control + Alt + T y
     escribir `bash /media/*/*/instalar-asistente.sh`. Funciona aunque el nombre del pendrive tenga espacios. Si
     los archivos están dentro de otra carpeta: `bash "$(find /media -name instalar-asistente.sh | head -n 1)"`.
     Las dos formas están en el LEEME.txt y como comentario dentro de instalar-asistente.desktop.

5. **No se hizo** el programa para reparar Orca ni para instalar Claude Code en Linux: Panky lo pedirá después.

## Pruebas

- pruebas/test_version_027.py: el desinstalador sale en silencio antes de preguntar o borrar; un solo DelTree,
  solo con "Sí" y con "No" por defecto; portable no borra si se dice que no; el .deb no toca la carpeta personal;
  el instalador de Linux corre de verdad (con bash) sin voces, en una carpeta con espacios, pita y deja el registro.
- Prueba real en Windows: ver detalle.txt (instalar en una carpeta de prueba, desinstalar en silencio y
  comprobar que los datos siguen).
