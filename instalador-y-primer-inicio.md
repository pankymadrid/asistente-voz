# Instalador, primer inicio, donaciones y versión para Debian

Definido por Punky el 6 de diciembre de 2026. Se suma a todo lo de version-0.2.md, sin eliminar nada.

## Instalador para Windows (.exe)
- Un solo archivo .exe que instala el asistente, hecho con una herramienta libre y accesible con NVDA (recomendado: Inno Setup; alternativa: NSIS).
- Pasos del instalador, en este orden:
  1. Bienvenida.
  2. Licencia: texto de la GPL-2.0-or-later, con una casilla "Acepto la licencia". Sin aceptar, no se puede seguir.
  3. Permisos: explicación simple de lo que el asistente puede hacer (escuchar el micrófono solo mientras se mantiene la tecla, abrir programas, leer carpetas permitidas, conectarse a internet solo para órdenes con internet), con una casilla "Acepto los permisos".
  4. Un botón para guardar una copia de la licencia y de la información de permisos (por ejemplo en Documentos). Además, ambos textos quedan instalados en la carpeta del programa.
  5. Lugar de instalación en el disco (por defecto, la carpeta de programas del usuario, para no pedir permiso de administrador si no hace falta).
  6. Accesos directos: casillas para crear un ícono en el escritorio y en el menú Inicio. Windows 10 no deja que los programas se anclen solos a la barra de tareas; el instalador explica cómo anclarlo a mano.
  7. Instalación.
  8. Pantalla final: botón "Hacer un donativo" (abre la página de donaciones) y casilla "Abrir el asistente ahora", antes de cerrar.
- El instalador incluye todo lo necesario (Python, Vosk y el modelo en español, voces, sonidos), para que funcione sin instalar nada más.
- Desinstalador incluido, que pregunta si borrar también los datos personales guardados.

## Donaciones
- El programa es gratuito y libre. Las donaciones son voluntarias y nunca bloquean ninguna función.
- Una vez al mes, al iniciar, una ventana accesible pide amablemente una donación, con botones: "Donar", "Ya doné" y "Recordarme el próximo mes".
- La ventana no vuelve a aparecer si:
  - la persona marcó "Ya doné" o donó desde la ventana, o
  - pagó o donó al descargar el programa (con un código de agradecimiento que se ingresa en el instalador o en la configuración).
- En la configuración se puede volver a ver la opción de donar en cualquier momento.
- Para quienes ya donaron o pagaron: una vez al año, contado desde la instalación, aparece un mensaje de agradecimiento que invita a volver a donar. Debe agradecer el apoyo y decir que sin esos donativos el proyecto no podría existir. Ejemplo: "Gracias por apoyar este proyecto. Sin donativos como el tuyo, no podría existir. Si puedes, ayúdanos a seguir un año más." Botones: "Donar de nuevo" y "Ahora no". Nunca bloquea ninguna función.
- La página de donaciones todavía no existe: dejar la dirección en un solo lugar configurable, para ponerla cuando esté lista.

## Primer inicio
- La primera vez que se abre, el asistente pregunta si el computador es personal o compartido.
- Si es personal: pregunta, de forma opcional, cómo quiere que lo traten (nombre o sobrenombre) y lo usa para saludar y hablarle. Estos datos se guardan solo en el computador, en la carpeta del usuario, y se pueden cambiar o borrar en la configuración.
- Si es compartido: no guarda datos personales, y trata a todos de forma neutra.
- Se puede cambiar después en la configuración.

## Permiso para las carpetas personales
- Antes de dar permiso para usar una carpeta personal o una carpeta nueva, el asistente pide confirmar con la contraseña del equipo:
  - En Windows: la ventana de credenciales propia de Windows (contraseña o PIN de la cuenta). Si la cuenta no tiene contraseña, pide confirmar con Control derecho + Enter.
  - En Linux: la contraseña de superusuario, con la ventana de autenticación del sistema (pkexec / polkit).
- El asistente nunca guarda ni ve la contraseña: la revisa el sistema operativo.

## Versión para Debian 13 Trixie
- Paquete .deb que se instala con: sudo apt install ./nombre-del-paquete.deb
- Debe funcionar en Cinnamon (sesión X11) y, más adelante, en XFCE.
- Habla por speech-dispatcher (la misma voz que usa Orca).
- La tecla para hablar en Linux necesita leer el teclado de todo el sistema: el instalador agrega al usuario al grupo necesario o usa el método de X11, explicándolo antes.
- Misma licencia, mismo primer inicio, mismos permisos y misma ventana de donaciones.
- Se prepara en Windows; la prueba real se hace en Debian. Antes hay que revisar Orca, que no funciona bien en ese Debian.

## Registro voluntario de donantes y pagos
- El registro es siempre voluntario. Descargar e instalar nunca exige dar datos.
- Sirve para que quien donó o pagó no vuelva a ver la ventana mensual de donaciones.
- Datos mínimos (todos opcionales salvo el tipo de uso): nombre o sobrenombre, correo, y tipo de uso: personal, o institución o empresa.
- Cómo funciona en el programa:
  - Al donar o pagar (en la web del proyecto, cuando exista), la persona recibe un código de agradecimiento.
  - El código se ingresa en el instalador (paso opcional) o en la configuración, y apaga la ventana mensual.
  - El código se revisa sin internet: va firmado digitalmente por el proyecto (por ejemplo con Ed25519). La clave privada para firmar la guarda solo Punky, nunca va en el repositorio. El programa solo lleva la clave pública.
  - "Ya doné" sigue funcionando sin código, por confianza.
- Si la persona elige "institución o empresa", el programa y la web informan sobre el plan empresarial de pago: instalación en varios equipos, capacitación, soporte prioritario, ajustes a medida y factura. El programa sigue siendo libre y gratuito también para ellas (licencia GPL); lo que se paga es el servicio.
- Privacidad:
  - Los datos del registro se guardan solo en el computador del usuario, hasta que exista la web; nada se envía sin permiso explícito.
  - Política de privacidad simple, en un archivo PRIVACIDAD.md y visible en el instalador, escrita pensando en la ley chilena de datos personales (Ley 21.719, que según la Ley 21.855 empieza a regir el 15 de octubre de 2027).
  - Se pueden ver, cambiar y borrar los datos desde la configuración.
- Los pagos los maneja una plataforma de pagos externa; el proyecto nunca guarda tarjetas ni cuentas bancarias. La plataforma se elegirá más adelante.
- Esto no es asesoría legal: revisar con un abogado cuando el proyecto crezca.
