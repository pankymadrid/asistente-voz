# Política de privacidad de Kuruf

Versión 1.2, del 8 de diciembre de 2026 (Kuruf 0.2.6: Wikipedia, búsqueda en internet
y las conexiones de la configuración avanzada, todas apagadas de fábrica).
La versión 1.1, del 7 de diciembre de 2026, cambió solo el nombre a Kuruf.

> Esto no es asesoría legal. Está escrito pensando en la ley chilena de datos
> personales (Ley 21.719, que según la Ley 21.855 empieza a regir el 15 de
> octubre de 2027). Hay que revisarlo con un abogado cuando el proyecto crezca.

## En pocas palabras

- Kuruf funciona **sin enviar nada a internet**. Tu voz se convierte en
  texto dentro de tu computador. Solo usa internet cuando tú le pides algo
  de internet (ver la sección Internet).
- Lo que guarda (configuración, tu nombre si lo das y el registro de donante
  si lo llenas) queda **solo en tu computador**, en tu carpeta de usuario.
- Todo es **voluntario**: descargar, instalar y usar Kuruf nunca exige
  dar datos.
- Puedes **ver, cambiar y borrar** tus datos cuando quieras, desde la configuración.
- **Nunca** guardamos tarjetas ni cuentas bancarias.

## Quién es responsable

El proyecto Kuruf (antes "Asistente de voz"), a cargo de Punky. Mientras no exista la página web
del proyecto, no hay un servidor que reciba datos: todo queda en tu equipo. Cuando
exista la web, aquí se publicará un correo de contacto para ejercer tus derechos.

## Qué datos usa Kuruf, para qué y dónde quedan

| Dato | Para qué | Dónde queda | ¿Es obligatorio? |
|---|---|---|---|
| Tu voz, solo mientras mantienes apretada la tecla | Entender la orden | No se guarda. Se transforma en texto en tu equipo y se descarta | Solo si quieres hablarle |
| El texto de la orden | Hacer la orden y anotar errores en el registro del programa (asistente.log) | Tu equipo | Sí, para usar Kuruf |
| Si el computador es personal o compartido | Saber si puede guardar tu nombre | Tu equipo | Sí, pero puedes decidirlo después |
| Tu nombre o sobrenombre | Saludarte y hablarte | Tu equipo (solo si el computador es personal) | No |
| Carpetas permitidas y nombres propios | Abrir tus programas y carpetas | Tu equipo | No |
| Registro de donante: nombre, correo y tipo de uso | Recordar que apoyaste el proyecto y, si es una institución, informarte del plan empresarial | Tu equipo | No (el tipo de uso solo si te registras) |
| Código de agradecimiento | Dejar de pedirte donaciones | Tu equipo. Se revisa sin internet | No |
| Eventos de la agenda (desde 0.2.3) | Recordarte tus eventos | Tu equipo (agenda.json) | No |
| Palabra que preguntas al diccionario (desde 0.2.3) | Buscar su significado | Se envía a Wikcionario; no se guarda | Solo si usas esa orden |
| Correo de tu calendario y claves de IA (desde 0.2.3) | Conectar servicios en el futuro | Tu equipo; las claves cifradas en el llavero del sistema | No |

Los archivos quedan en:

- Windows: `%APPDATA%\Kuruf` (por ejemplo `C:\Users\tu-usuario\AppData\Roaming\Kuruf`).
- Linux: `~/.config/kuruf`.
- Desde 0.2.5, la primera vez que se abre Kuruf copia los datos de la carpeta de las versiones anteriores
  (`%APPDATA%\AsistenteVoz` o `~/.config/asistente-voz`) a la nueva. La carpeta anterior no se borra: se puede
  borrar a mano.
- Versión portable para pendrive (desde 0.2.4): en la carpeta `datos`, junto a `Kuruf.exe`, en el mismo
  pendrive. En ese modo Kuruf no escribe nada en el computador donde lo usas: nada en `%APPDATA%`, nada en
  el registro de Windows, no se inicia al encender y no guarda claves en el Administrador de credenciales. Para
  borrar tus datos, borra la carpeta `datos` (o usa el botón "Desinstalar Kuruf" de la configuración).

## La contraseña del equipo

Antes de dar permiso para usar tus carpetas personales o una carpeta nueva, el
asistente te pide confirmar con la contraseña del equipo. Esa contraseña la
escribes en la ventana propia de Windows (o de Linux) y **la revisa el sistema
operativo**. Kuruf no la guarda, no la anota en ningún registro ni la envía
a ningún lado.

## Internet

- Desde la versión 0.2.3, una sola orden usa internet: "qué significa [palabra]".
  Envía **solo la palabra** a Wikcionario (es.wiktionary.org, de la Fundación
  Wikimedia), sin tu nombre ni otros datos. Si instalas el diccionario sin internet,
  no envía nada.
- La **agenda** queda solo en tu equipo (agenda.json en la carpeta de datos). La
  conexión con Google Calendar, Outlook, iCloud o CalDAV está preparada pero
  **no conectada**: hoy no se envía nada.
- Las **claves** de inteligencias artificiales, si las escribes, se guardan cifradas
  en el Administrador de credenciales de Windows (o el llavero de Linux), nunca en
  config.ini. Hoy la conexión con IA está preparada pero no conectada.
- Desde la versión 0.2.6, "qué es" y "quién fue" envían **solo el tema** a
  Wikipedia (es.wikipedia.org, de la Fundación Wikimedia).
- "Busca en internet" solo abre tu navegador con la búsqueda: Kuruf no envía nada;
  el buscador que elegiste (Google de fábrica) recibe la búsqueda desde tu navegador.
- La **búsqueda de archivos** usa el índice de Windows dentro de tu equipo: no envía nada.
- La **configuración avanzada** trae conexiones apagadas de fábrica. Si activas una,
  envía solo lo necesario: clima y calidad del aire, el nombre de la ciudad a Open-Meteo;
  monedas, nada personal a mindicador.cl; farmacias, la lista se descarga del Ministerio de
  Salud y la comuna se filtra en tu equipo; radios, el nombre de la radio a radio-browser.info;
  noticias y podcasts, solo se leen las direcciones RSS que tú escribes. Las claves que
  escribas allí se guardan cifradas, como las de IA.
- Para saber si hay conexión, Kuruf le pregunta a Windows, sin enviar nada.
- Si más adelante conectas una IA por internet (opción de la configuración), lo
  que le pidas a esa IA se enviará a la empresa que elijas, con sus propias reglas
  de privacidad. Esa opción viene apagada.
- Los botones "Donar" y "Más información" solo abren la página web en tu navegador.

## Pagos y donaciones

Los pagos y donaciones los maneja una plataforma de pagos externa, que se elegirá
más adelante. El proyecto **nunca** guarda tarjetas ni cuentas bancarias.

## Tus derechos

Según la ley chilena puedes pedir **acceso**, **rectificación**, **supresión**,
**oposición**, **portabilidad** y **bloqueo** de tus datos. Como hoy todo queda en
tu computador, puedes hacerlo tú mismo:

- **Ver y cambiar:** Configuración → "Quién usa este computador" y "Donaciones y
  registro voluntario" → "Registro voluntario de donantes".
- **Borrar:** los botones "Borrar mi nombre" y "Borrar mis datos". Al desinstalar,
  el desinstalador pregunta si borrar también todos tus datos guardados.
- **Llevártelos:** el archivo `config.ini` de la carpeta de datos se puede abrir
  con el Bloc de notas y copiar.

## Niños, niñas y adolescentes

Kuruf no pide la edad ni datos especiales. Si lo usa una persona menor de
edad, se recomienda marcar el computador como compartido o no dar el nombre.

## Cambios a esta política

Si cambia, se anotará aquí la nueva versión y la fecha, y el instalador mostrará
el texto nuevo.
