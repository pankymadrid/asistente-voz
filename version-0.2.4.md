# Versión 0.2.4: idioma, desinstalar, tutorial y versión portable

Fecha: 7 de diciembre de 2026. Pedido en orden.txt (con lo agregado por Panky a las 12:45).

## Qué hay de nuevo

1. **Español o inglés.**
   - El instalador empieza con una ventana "Idioma / Language" que se lee en voz alta: "Elige el idioma.
     Choose your language. Español o English. Flechas para cambiar y Enter para aceptar". Español viene elegido.
   - Todos los textos propios del instalador están en los dos idiomas.
   - El asistente guarda el idioma en config.ini (`[general] idioma`) y se puede cambiar en la configuración,
     "Idioma / Language", sin reiniciar.
   - En inglés están la configuración, el tutorial, la ayuda, la consola, la ventana "¿Seguro?", el menú del
     ícono y las frases habladas principales. Los textos están en textos_es.ini y textos_en.ini, que se
     corrigen con el Bloc de notas.
   - Reconocimiento de voz en inglés con el modelo vosk-model-small-en-us-0.15 (Apache 2.0) y órdenes básicas
     en ordenes_en.ini: what time is it, what day is it, read the title, where am I, help, tips, open...,
     volume up, open the settings, tutorial, close the assistant.
   - Siguen solo en español: fechas, agenda, diccionario, recetas, chistes, la batería y las ventanas
     secundarias (perfil, donaciones, IA, calendario, diccionario, atajos).

2. **Botón "Desinstalar el asistente..."** en la configuración, justo después de "Ayuda y contacto (F1)...".
   - Usa la misma función que Ayuda y contacto (que también lo mantiene).
   - Pregunta primero, en voz alta: "¿Seguro que quieres desinstalar el asistente? Control derecho más Enter
     para aceptar, Control derecho más Escape para cancelar". El foco queda en No.
   - Instalado: abre el desinstalador y cierra el asistente. El desinstalador pregunta si borrar los datos.
   - Portable: explica que basta con borrar la carpeta del pendrive y ofrece borrar solo los datos personales.

3. **Tutorial.**
   - Se abre al terminar la instalación (casilla "Abrir el asistente y el tutorial ahora") y cada vez que
     arranca el asistente, después del saludo.
   - Casilla "No volver a mostrar este tutorial al iniciar" en el tutorial y en la configuración.
   - Cada parte del tutorial es un cuadro que recibe el foco con Tab (Shift + Tab vuelve). El asistente
     además lo lee en voz alta; un toque en Control derecho lo calla.
   - Botones: Leer de nuevo, Practicar ahora (pide decir "hola" y felicita) y Cerrar. Escape cierra.
   - Dice los atajos que están configurados de verdad.
   - Se abre con Control derecho + T (configurable), diciendo "tutorial" o desde la configuración y la ayuda.

4. **Control derecho + F11** dice el programa y el título: "Brave: Gmail".

5. **Versión portable para pendrive (Windows).**
   - Con portable.ini junto a AsistenteVoz.exe, los datos van en la carpeta "datos" del pendrive. No escribe
     nada en el computador: ni en %APPDATA%, ni en el registro, ni claves en el Administrador de
     credenciales. La casilla "Iniciar al encender" queda desactivada, con la explicación.
   - La primera vez pregunta el idioma en los dos idiomas ("Español: aprieta 1. English: press 2") y después
     abre el tutorial.
   - Lleva la carpeta NVDA con el instalador de NVDA 2026.3.2 y su licencia, y un LEEME.txt en los dos idiomas.
   - `empaquetar\construir_windows.py --portable` la arma sola (carpeta y .zip).

## Decisiones seguras

- La ventana de idioma del instalador es propia y no la de Inno Setup (ShowLanguageDialog=no): la de Inno
  Setup aparece antes de que corra el código y no se puede hacer hablar. Si se elige English, el instalador
  se vuelve a abrir en inglés.
- Las licencias, los permisos y la privacidad del instalador siguen en español (en inglés se avisa).
- "abre proyecto asistente" abre la carpeta proyecto-asistente.

## Pendiente

- Linux: una versión que arranque sin instalar (hoy la carpeta pendrive-linux instala desde el pendrive).
- Traducir al inglés las ventanas secundarias, fechas, agenda y el resto de órdenes.
- Licencia, permisos y privacidad en inglés.
- Probar con NVDA de verdad: el tutorial con Tab, el instalador en inglés instalando, la versión portable en
  otro computador.
