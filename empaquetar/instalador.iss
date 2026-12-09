; Kuruf, asistente de voz accesible (nombre provisorio desde 0.2.5)
; Copyright (C) 2026 Punky y colaboradores
; Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
;
; Instalador para Windows, hecho con Inno Setup (ver instalador-y-primer-inicio.md).
; No compilar directo: lo compila empaquetar\construir_windows.py, que le pasa
; la versión, la dirección de donaciones (de proyecto.ini), las carpetas y NVDA.
;
; El instalador HABLA desde que se abre (versión 0.2.2):
;   - Sin lector de pantalla, usa la voz de Windows (SAPI) y lee cada paso, y
;     además lo que tiene el foco: botones, casillas, opciones y campos.
;   - Con NVDA funcionando, habla por NVDA (nvdaControllerClient.dll), para no
;     hablar con dos voces. Con JAWS, por JAWS. Con el Narrador, se calla: el
;     Narrador ya lee el instalador.
;   - F5 repite lo último que dijo, F6 lee el texto completo de la página y
;     Control lo calla. También está el botón "Repetir".
;
; Versión 0.2.4: español o inglés. Lo primero es elegir el idioma, en una ventana
; propia que también se lee en voz alta (la ventana de idioma de Inno Setup sale
; antes de que corra el código, así que no se puede hacer hablar). Si se elige
; English, el instalador se vuelve a abrir con /LANG=en. Todos los textos propios
; están en [CustomMessages], con es. y en. El idioma elegido queda en
; %APPDATA%\Kuruf\idioma.txt; Kuruf lo lee al iniciar y lo borra.
;
; Pasos, en este orden:
;   0. Idioma: Español o English (versión 0.2.4).
;   1. Bienvenida.
;   2. Solo si no hay lector de pantalla: instalar NVDA, activar el Narrador o
;      seguir sin lector de pantalla.
;   3. Licencia GPL 2 o posterior, con la casilla "Acepto la licencia".
;   4. Permisos, con la casilla "Acepto los permisos".
;   5. Política de privacidad.
;   6. Botón para guardar una copia de la licencia, los permisos y la privacidad.
;   7. Lugar de instalación (por defecto, la carpeta de programas del usuario).
;   8. Accesos directos: escritorio y menú Inicio (0.2.8: sin sugerir anclar a la barra de tareas).
;   9. Tipo de instalación (versión 0.2.3): liviana (recomendada; el diccionario busca en
;      internet) o completa (diccionario sin internet, que se prepara después desde la
;      configuración). La elección queda en %APPDATA%\Kuruf\instalacion.txt.
;  10. Código de agradecimiento (opcional).
;  11. Instalación.
;  12. Pantalla final: "Hacer un donativo" y "Abrir Kuruf y el tutorial ahora".
;
; Versión 0.2.9:
;   - Al actualizar no se vuelve a preguntar el idioma: se usa el que ya estaba
;     elegido (config.ini de Kuruf o, si no está, el del instalador anterior).
;   - Si Kuruf está abierto, el instalador lo dice en voz alta, lo cierra solo (igual
;     que Windows al apagar: Kuruf se despide y se cierra bien) y lo vuelve a abrir
;     al terminar. Así no aparece la pantalla de "cerrar aplicaciones" por Kuruf.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef UrlDonaciones
  #define UrlDonaciones ""
#endif
#ifndef Fuente
  #define Fuente "..\construccion\dist\Kuruf"
#endif
#ifndef Textos
  #define Textos "..\construccion\textos"
#endif
#ifndef Salida
  #define Salida "..\dist"
#endif
#ifndef NvdaDir
  #define NvdaDir "..\construccion\nvda"
#endif

[Setup]
AppId={{B8E2C9A4-5D0F-4A7E-9C1B-3F6A2D8E7C10}
AppName=Kuruf
AppVersion={#AppVersion}
AppVerName=Kuruf {#AppVersion}
AppPublisher=Proyecto Kuruf
AppCopyright=Copyright (C) 2026 Punky y colaboradores. GPL 2 o posterior.
; Por defecto en la carpeta de programas del usuario: no pide permiso de administrador.
PrivilegesRequired=lowest
; 0.2.5: mismo AppId que antes, así que instalar Kuruf encima de la versión anterior la
; actualiza (y usa la misma carpeta, con UsePreviousAppDir) en vez de dejar dos programas.
DefaultDirName={autopf}\Kuruf
UsePreviousAppDir=yes
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes
DisableReadyPage=no
; 0.2.8: diseño para baja visión, como Kuruf: fondo oscuro (morado), letras blancas y letra
; grande (ver [LangOptions]). Con el contraste alto de Windows activado, Inno Setup usa los
; colores de Windows.
WizardStyle=modern dark
WizardBackColor=#1a0830
WizardBackColorDynamicDark=#1a0830
; Decisión segura (0.2.4): la ventana de idioma es propia (ver ElegirIdioma), para que
; se lea en voz alta. Por eso la de Inno Setup no se muestra, y sin /LANG va el español.
ShowLanguageDialog=no
LanguageDetectionMethod=none
OutputDir={#Salida}
OutputBaseFilename=Kuruf-{#AppVersion}-instalador
SetupIconFile=..\iconos\kuruf.ico
UninstallDisplayIcon={app}\Kuruf.exe
UninstallDisplayName=Kuruf
; 0.2.5: compresión más fuerte (antes lzma2/max).
Compression=lzma2/ultra64
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Si Kuruf (o la versión anterior, Asistente de voz) está abierto, el instalador y el desinstalador lo avisan.
AppMutex=Local\Kuruf,Local\AsistenteVozAccesible
CloseApplications=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[LangOptions]
; 0.2.8: letra grande. 24 puntos haría el asistente más alto que una pantalla de 1080 con
; escala de 125 %, así que se usa la más grande que cabe sin cortar el texto (ver version-0.2.8.md).
es.DialogFontSize=14
en.DialogFontSize=14
es.WelcomeFontSize=22
en.WelcomeFontSize=22
es.TitleFontSize=36
en.TitleFontSize=36

[Tasks]
Name: "escritorio"; Description: "{cm:TareaEscritorio}"
Name: "menuinicio"; Description: "{cm:TareaMenuInicio}"

[Files]
; Primero lo que se usa mientras el instalador se muestra, para que salga al tiro
; (con la compresión sólida, sacar un archivo obliga a descomprimir los anteriores).
; Pieza oficial de NV Access para hablar por NVDA (LGPL 2.1), de 32 bits como este instalador.
Source: "{#NvdaDir}\nvdaControllerClient.dll"; Flags: dontcopy
; Textos que se muestran durante la instalación (no se instalan: ya van en {app}).
Source: "{#Textos}\*"; Flags: dontcopy
#ifdef NvdaExe
; Instalador oficial de NVDA (GPL 2 o posterior), sin cambios. Solo se usa si se elige.
Source: "{#NvdaDir}\{#NvdaExe}"; Flags: dontcopy nocompression
#endif
Source: "{#Fuente}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[InstallDelete]
; 0.2.5: al actualizar desde "Asistente de voz" se quitan el programa viejo y sus accesos directos,
; que apuntarían a un archivo que ya no se usa. Los datos personales no se tocan.
Type: files; Name: "{app}\AsistenteVoz.exe"
Type: files; Name: "{app}\AsistenteVoz-texto.exe"
Type: files; Name: "{autodesktop}\Asistente de voz.lnk"
Type: files; Name: "{autoprograms}\Asistente de voz.lnk"

[Icons]
Name: "{autodesktop}\Kuruf"; Filename: "{app}\Kuruf.exe"; Comment: "Kuruf, asistente de voz accesible"; Tasks: escritorio
Name: "{autoprograms}\Kuruf"; Filename: "{app}\Kuruf.exe"; Comment: "Kuruf, asistente de voz accesible"; Tasks: menuinicio

[Run]
; 0.2.4: la casilla final abre Kuruf y el tutorial.
Filename: "{app}\Kuruf.exe"; Parameters: "--tutorial"; Description: "{cm:AbrirTutorial}"; Flags: postinstall nowait skipifsilent
; 0.2.8: actualización automática (Kuruf corre el instalador en silencio con /REABRIR=1):
; al terminar vuelve a abrir Kuruf, que avisa "Kuruf se actualizó a la versión X".
Filename: "{app}\Kuruf.exe"; Parameters: "--actualizado"; Flags: nowait; Check: DebeReabrir

[Messages]
es.FinishedLabel=Kuruf quedó instalado.%n%nKuruf es gratuito y libre. Si quieres apoyarlo, usa el botón "Hacer un donativo".
en.FinishedLabel=Kuruf is installed.%n%nKuruf is free software. If you want to support it, use the "Make a donation" button.

[CustomMessages]
; ---- Ventana de idioma: igual en los dos idiomas, porque todavía no se eligió.
es.IdiomaTitulo=Idioma / Language
en.IdiomaTitulo=Idioma / Language
es.IdiomaTexto=Elige el idioma. Choose your language.
en.IdiomaTexto=Elige el idioma. Choose your language.
es.IdiomaHablado=Elige el idioma. Choose your language. Español o English. Flechas para cambiar y Enter para aceptar. Arrows to change, Enter to accept.
en.IdiomaHablado=Elige el idioma. Choose your language. Español o English. Flechas para cambiar y Enter para aceptar. Arrows to change, Enter to accept.
es.IdiomaAceptar=Aceptar / OK
en.IdiomaAceptar=Aceptar / OK
es.IdiomaSalir=Salir / Exit
en.IdiomaSalir=Salir / Exit
; ---- Tareas, casilla final y textos generales.
es.TareaEscritorio=Crear un ícono en el &escritorio
en.TareaEscritorio=Create a &desktop icon
es.TareaMenuInicio=Crear un ícono en el menú &Inicio
en.TareaMenuInicio=Create a &Start menu icon
es.AbrirTutorial=Abrir Kuruf y el tutorial ahora
en.AbrirTutorial=Open Kuruf and the tutorial now
es.YaInstaladaTitulo=Kuruf ya está instalado
en.YaInstaladaTitulo=Kuruf is already installed
es.YaInstalada=Kuruf %1 ya está instalado y es la versión más reciente. Puedes repararlo (vuelve a copiar el programa sin tocar tu configuración ni tus datos) o salir.
en.YaInstalada=Kuruf %1 is already installed and it is the latest version. You can repair it (copies the program again without touching your settings or data) or exit.
es.BotonReparar=&Reparar
en.BotonReparar=&Repair
es.BotonSalir=&Salir
en.BotonSalir=E&xit
es.TeclasReparar=Enter repara; Escape sale.
en.TeclasReparar=Enter repairs; Escape exits.
es.ActualizarTitulo=Actualizar Kuruf
en.ActualizarTitulo=Update Kuruf
es.Actualizar=Tienes Kuruf %1. Este instalador lo actualiza a la versión %2 y conserva tu configuración y tus datos.
en.Actualizar=You have Kuruf %1. This installer updates it to version %2 and keeps your settings and data.
es.BotonActualizar=&Actualizar a la versión %1
en.BotonActualizar=&Update to version %1
es.TeclasActualizar=Enter actualiza; Escape sale.
en.TeclasActualizar=Enter updates; Escape exits.
es.MasNuevaTitulo=Ya tienes una versión más nueva
en.MasNuevaTitulo=You already have a newer version
es.MasNueva=Ya tienes instalada una versión más nueva de Kuruf (%1). Este instalador tiene la versión %2, que es más antigua. Lo recomendado es salir sin instalar.
en.MasNueva=You already have a newer version of Kuruf installed (%1). This installer has version %2, which is older. It is recommended to exit without installing.
es.BotonInstalarAntigua=&Instalar igual la versión antigua
en.BotonInstalarAntigua=&Install the older version anyway
es.TeclasMasNueva=Enter sale sin instalar. Para instalar igual la antigua, aprieta Tab y después Enter.
en.TeclasMasNueva=Enter exits without installing. To install the older one anyway, press Tab and then Enter.
es.NadaDicho=Todavía no he dicho nada.
en.NadaDicho=I haven't said anything yet.
es.TeclasSiNo=Aprieta Alt más S para sí, o Alt más N para no.
en.TeclasSiNo=Press Alt plus Y for yes, or Alt plus N for no.
es.TeclaSeguir=Aprieta Enter para seguir.
en.TeclaSeguir=Press Enter to continue.
es.Marcada=marcada
en.Marcada=checked
es.SinMarcar=sin marcar
en.SinMarcar=not checked
es.Abriendo=Abriendo el instalador de Kuruf.
en.Abriendo=Opening the Kuruf installer.
es.CierroKuruf=Kuruf está abierto: lo cierro para actualizarlo y lo vuelvo a abrir al terminar.
en.CierroKuruf=Kuruf is open: I am closing it to update it, and I will open it again when it is done.
; ---- Lo que se dice en cada página (%1 y %2 los completa el instalador).
es.HablaBienvenida=Bienvenida al instalador de Kuruf, el asistente de voz accesible, versión %1. Este instalador habla. Teclas: F5 repite lo último que dije, F6 lee todo el texto de la página, Control me calla y Tab recorre las opciones. Para seguir, aprieta Alt más S, el botón Siguiente. Para salir, aprieta Escape.
en.HablaBienvenida=Welcome to the installer of Kuruf, the accessible voice assistant, version %1. This installer talks. Keys: F5 repeats the last thing I said, F6 reads the whole page, Control silences me and Tab moves through the options. To continue, press Alt plus N, the Next button. To exit, press Escape.
es.HablaSinLector=Este computador no tiene lector de pantalla funcionando. Un lector de pantalla lee en voz alta todo lo que pasa en Windows. Hay tres opciones; elige con las flechas arriba y abajo. Uno: instalar NVDA, gratuito y libre; es la opción recomendada y ya está elegida. Dos: activar el Narrador de Windows ahora. Tres: seguir sin lector de pantalla; yo te iré leyendo cada paso. Después aprieta Alt más S, Siguiente.
en.HablaSinLector=This computer has no screen reader running. A screen reader reads aloud everything that happens in Windows. There are three options; choose with the up and down arrows. One: install NVDA, free software; it is the recommended option and it is already chosen. Two: turn on Windows Narrator now. Three: continue without a screen reader; I will read each step to you. Then press Alt plus N, Next.
es.HablaLicencia=Licencia. Kuruf es software libre, con la licencia GPL 2 o posterior. Para escuchar la licencia completa, aprieta F6; dura varios minutos. Para seguir, marca la casilla Acepto la licencia con Alt más A, y luego aprieta Alt más S.
en.HablaLicencia=License. Kuruf is free software, under the GPL 2 or later license. To hear the whole license, press F6; it takes several minutes. To continue, check the box I accept the license with Alt plus A, and then press Alt plus N.
es.HablaPermisos=Permisos: lo que Kuruf puede hacer en tu computador. Para escucharlo completo, aprieta F6. Para seguir, marca la casilla Acepto los permisos con Alt más P, y luego aprieta Alt más S.
en.HablaPermisos=Permissions: what Kuruf can do on your computer. The text is in Spanish. To hear it all, press F6. To continue, check the box I accept the permissions with Alt plus P, and then press Alt plus N.
es.HablaPrivacidad=Privacidad: qué datos usa Kuruf y dónde quedan. No hay que aceptar nada. Para escucharla completa, aprieta F6. Para seguir, Alt más S.
en.HablaPrivacidad=Privacy: what data Kuruf uses and where it stays. The text is in Spanish. You do not have to accept anything. To hear it all, press F6. To continue, Alt plus N.
es.HablaCopia=Guardar una copia. Este paso es opcional. El botón Guardar una copia en Documentos, con Alt más G, guarda la licencia, los permisos y la privacidad en Documentos, carpeta Kuruf. Para seguir, Alt más S.
en.HablaCopia=Save a copy. This step is optional. The button Save a copy in Documents, with Alt plus S, saves the license, the permissions and the privacy policy in Documents, folder Kuruf. To continue, Alt plus N.
es.HablaCarpeta=Carpeta de instalación: %1. Aquí no se pide permiso de administrador. Lo normal es dejarla así y apretar Alt más S. Para elegir otra, Alt más E, Examinar.
en.HablaCarpeta=Installation folder: %1. No administrator permission is needed here. Usually you leave it as it is and press Alt plus N. To choose another one, Alt plus R, Browse.
es.HablaAccesos=Accesos directos. Hay dos casillas: %1Con las flechas te mueves y con la barra espaciadora marcas o desmarcas. Para seguir, Alt más S.
en.HablaAccesos=Shortcuts. There are two boxes: %1Move with the arrows and check or uncheck with the space bar. To continue, Alt plus N.
es.HablaTipo=Tipo de instalación. Hay dos opciones; elige con las flechas arriba y abajo. Uno: liviana, la recomendada. El diccionario, cuando preguntas qué significa una palabra, busca en internet, en Wikcionario. Dos: completa. Además deja preparado un diccionario sin internet, que se descarga después desde la configuración, del orden de 100 megabytes. %1 Para seguir, Alt más S.
en.HablaTipo=Installation type. There are two options; choose with the up and down arrows. One: light, the recommended one. The dictionary, when you ask what a word means, searches the internet, in Wiktionary. Two: full. It also prepares a dictionary without internet, which is downloaded later from the settings, about 100 megabytes. The dictionary is in Spanish. %1 To continue, Alt plus N.
es.TipoCompleta=Está elegida la completa.
en.TipoCompleta=Full is chosen.
es.TipoLiviana=Está elegida la liviana.
en.TipoLiviana=Light is chosen.
es.HablaCodigo=Código de agradecimiento, opcional. Si donaste o pagaste al descargar, escribe tu código o pégalo con Control más V. Si no tienes, déjalo vacío. Para seguir, Alt más S.
en.HablaCodigo=Thank-you code, optional. If you donated or paid when downloading, type your code or paste it with Control plus V. If you have none, leave it empty. To continue, Alt plus N.
es.HablaListo=Listo para instalar. Para escuchar el resumen, aprieta F6. Para instalar, aprieta Alt más I. Para volver atrás, Alt más A.
en.HablaListo=Ready to install. To hear the summary, press F6. To install, press Alt plus I. To go back, Alt plus B.
es.HablaPreparando=Preparando la instalación.
en.HablaPreparando=Preparing the installation.
es.HablaInstalando=Instalando. Espera un momento; te aviso cuando termine.
en.HablaInstalando=Installing. Wait a moment; I will tell you when it is done.
es.HablaFinal=Listo: Kuruf quedó instalado. La casilla Abrir Kuruf y el tutorial ahora está %1. El tutorial te enseña los comandos básicos. Si quieres apoyar el proyecto, el botón Hacer un donativo está en Alt más D. Para terminar, aprieta Enter, Finalizar.
en.HablaFinal=Done: Kuruf is installed. The box Open Kuruf and the tutorial now is %1. The tutorial teaches you the basic commands. If you want to support the project, the Make a donation button is at Alt plus D. To finish, press Enter, Finish.
; ---- Lo que tiene el foco (sin lector de pantalla).
es.FocoCasilla=%1, casilla %2. Se marca con la barra espaciadora.
en.FocoCasilla=%1, check box %2. Check it with the space bar.
es.FocoOpcion=%1, opción elegida. Las otras, con las flechas.
en.FocoOpcion=%1, option chosen. The others, with the arrows.
es.FocoItem=%1, casilla %2.
en.FocoItem=%1, check box %2.
es.FocoTexto=Texto de la página. Para escucharlo entero, aprieta F6; para callarme, Control.
en.FocoTexto=Page text. To hear all of it, press F6; to silence me, Control.
es.FocoResumen=Resumen de la instalación. Para escucharlo, aprieta F6.
en.FocoResumen=Installation summary. To hear it, press F6.
es.FocoCarpeta=Carpeta de instalación, campo para escribir: %1.
en.FocoCarpeta=Installation folder, edit field: %1.
es.FocoCodigo=Código de agradecimiento, campo para escribir. Es opcional: si no tienes, déjalo vacío.
en.FocoCodigo=Thank-you code, edit field. It is optional: if you have none, leave it empty.
es.FocoBoton=%1, botón.
en.FocoBoton=%1, button.
; ---- Páginas propias.
es.SinLectorTitulo=Este computador no tiene lector de pantalla
en.SinLectorTitulo=This computer has no screen reader
es.SinLectorDescripcion=Un lector de pantalla lee en voz alta todo lo que pasa en Windows.
en.SinLectorDescripcion=A screen reader reads aloud everything that happens in Windows.
es.SinLectorTexto=No encontré NVDA, JAWS ni el Narrador funcionando. Elige una opción con las flechas y aprieta Siguiente. NVDA es gratuito y libre (licencia GPL 2 o posterior), de NV Access.
en.SinLectorTexto=I did not find NVDA, JAWS or Narrator running. Choose an option with the arrows and press Next. NVDA is free software (GPL 2 or later license), by NV Access.
es.OpcionNvda=&Instalar NVDA (recomendado, gratuito y libre)
en.OpcionNvda=&Install NVDA (recommended, free software)
es.OpcionNarrador=Activar el &Narrador de Windows ahora
en.OpcionNarrador=Turn on Windows &Narrator now
es.OpcionSeguir=Seguir sin lector de pan&talla (el instalador te va leyendo)
en.OpcionSeguir=Continue without a screen &reader (the installer reads to you)
es.AbrirNvda=Voy a abrir NVDA. En unos segundos empezará a hablar con su propia voz, y desde ahí NVDA leerá este instalador. NVDA abrirá su ventana de bienvenida: para dejarlo instalado, elige Instalar NVDA en este computador. Windows pedirá permiso de administrador y esa ventana no se puede leer: aprieta Windows más T, luego Fin, luego Enter y luego Alt más S. Cuando termines con NVDA, vuelve a este instalador con Alt más Tab.
en.AbrirNvda=I am going to open NVDA. In a few seconds it will start talking with its own voice, and from then on NVDA will read this installer. NVDA will open its welcome window: to keep it installed, choose Install NVDA on this computer. Windows will ask for administrator permission and that window cannot be read: press Windows plus T, then End, then Enter and then Alt plus Y. When you are done with NVDA, come back to this installer with Alt plus Tab.
es.NoNvda=No pude abrir NVDA. Puedes descargarlo después desde nvaccess.org.
en.NoNvda=I could not open NVDA. You can download it later from nvaccess.org.
es.ActivarNarrador=Voy a activar el Narrador de Windows. Desde ahora te leerá él. Para apagarlo después, aprieta Control más Windows más Enter.
en.ActivarNarrador=I am going to turn on Windows Narrator. From now on it will read to you. To turn it off later, press Control plus Windows plus Enter.
es.NoNarrador=No pude activar el Narrador. Puedes activarlo con Control más Windows más Enter.
en.NoNarrador=I could not turn on Narrator. You can turn it on with Control plus Windows plus Enter.
es.CopiaGuardada=Guardé la licencia, los permisos y la política de privacidad en Documentos, carpeta "Kuruf".
en.CopiaGuardada=I saved the license, the permissions and the privacy policy in Documents, folder "Kuruf".
es.CopiaError=No pude guardar la copia en %1.
en.CopiaError=I could not save the copy in %1.
es.SinDonaciones=La página de donaciones todavía no está lista. Gracias por querer ayudar: puedes donar más adelante desde la configuración de Kuruf.
en.SinDonaciones=The donations page is not ready yet. Thank you for wanting to help: you can donate later from Kuruf's settings.
es.LicenciaTitulo=Licencia
en.LicenciaTitulo=License
es.LicenciaDescripcion=Kuruf es software libre, con la licencia GPL 2 o posterior. Léela y marca la casilla para seguir.
en.LicenciaDescripcion=Kuruf is free software, under the GPL 2 or later license. Read it and check the box to continue.
es.AceptoLicencia=&Acepto la licencia
en.AceptoLicencia=I &accept the license
es.PermisosTitulo=Permisos
en.PermisosTitulo=Permissions
es.PermisosDescripcion=Lo que Kuruf puede hacer en tu computador. Léelo y marca la casilla para seguir.
en.PermisosDescripcion=What Kuruf can do on your computer (text in Spanish). Read it and check the box to continue.
es.AceptoPermisos=Acepto los &permisos
en.AceptoPermisos=I accept the &permissions
es.PrivacidadTitulo=Privacidad
en.PrivacidadTitulo=Privacy
es.PrivacidadDescripcion=Qué datos usa Kuruf y dónde quedan. No hay que aceptar nada aquí.
en.PrivacidadDescripcion=What data Kuruf uses and where it stays (text in Spanish). You do not have to accept anything here.
es.CopiaTitulo=Guardar una copia
en.CopiaTitulo=Save a copy
es.CopiaDescripcion=Puedes guardar una copia de la licencia, los permisos y la privacidad. Este paso es opcional.
en.CopiaDescripcion=You can save a copy of the license, the permissions and the privacy policy. This step is optional.
es.CopiaTexto=El botón guarda los tres textos en Documentos, carpeta "Kuruf". Además, quedan instalados en la carpeta del programa.
en.CopiaTexto=The button saves the three texts in Documents, folder "Kuruf". They are also installed in the program folder.
es.CopiaBoton=&Guardar una copia en Documentos
en.CopiaBoton=&Save a copy in Documents
es.TipoTitulo=Tipo de instalación
en.TipoTitulo=Installation type
es.TipoDescripcion=Liviana (recomendada) o completa. Se puede cambiar después en la configuración.
en.TipoDescripcion=Light (recommended) or full. You can change it later in the settings.
es.TipoTexto=La liviana busca en internet el significado de las palabras (Wikcionario). La completa deja preparado un diccionario sin internet, que se descarga después desde la configuración (botón Diccionario), del orden de 100 MB.
en.TipoTexto=Light searches the internet for the meaning of words (Wiktionary, in Spanish). Full prepares a dictionary without internet, which is downloaded later from the settings (Dictionary button), about 100 MB.
es.OpcionLiviana=Instalación &liviana (recomendada)
en.OpcionLiviana=&Light installation (recommended)
es.OpcionCompleta=Instalación co&mpleta (con diccionario sin internet)
en.OpcionCompleta=&Full installation (with dictionary without internet)
es.CodigoTitulo=Código de agradecimiento (opcional)
en.CodigoTitulo=Thank-you code (optional)
es.CodigoDescripcion=Si donaste o pagaste al descargar, escribe o pega tu código y no te volveremos a pedir donaciones.
en.CodigoDescripcion=If you donated or paid when downloading, type or paste your code and we will not ask you for donations again.
es.CodigoTexto=Si no tienes código, deja el campo vacío y aprieta Siguiente. Se revisa sin internet. También puedes ingresarlo después en la configuración de Kuruf.
en.CodigoTexto=If you have no code, leave the field empty and press Next. It is checked without internet. You can also enter it later in Kuruf's settings.
es.CodigoCampo=&Código de agradecimiento:
en.CodigoCampo=Thank-you &code:
es.BotonDonar=Hacer un &donativo
en.BotonDonar=Make a &donation
es.BotonRepetir=&Repetir (F5)
en.BotonRepetir=&Repeat (F5)
es.SelectTasks=Elige los accesos directos que quieres.
en.SelectTasks=Choose the shortcuts you want.
es.FaltaLicencia=Para seguir, marca la casilla "Acepto la licencia" (con Alt más A o la barra espaciadora).
en.FaltaLicencia=To continue, check the box "I accept the license" (with Alt plus A or the space bar).
es.FaltaPermisos=Para seguir, marca la casilla "Acepto los permisos" (con Alt más P o la barra espaciadora).
en.FaltaPermisos=To continue, check the box "I accept the permissions" (with Alt plus P or the space bar).
es.Salir=¿Quieres salir de la instalación? Kuruf no quedará instalado.
en.Salir=Do you want to exit the installation? Kuruf will not be installed.
es.CodigoMalo=El código de agradecimiento no es válido. Kuruf quedó instalado igual; puedes ingresar el código después en la configuración, en "Donaciones y registro voluntario".
en.CodigoMalo=The thank-you code is not valid. Kuruf was installed anyway; you can enter the code later in the settings, in "Donations and voluntary registration".
; ---- Desinstalar.
es.BorrarDatos=¿Quieres borrar también tus datos personales guardados? Son la configuración, tu nombre y el registro de donante, si los diste. Si eliges No, quedan guardados por si vuelves a instalar Kuruf.
en.BorrarDatos=Do you also want to delete your saved personal data? It is the settings, your name and the donor registration, if you gave them. If you choose No, they are kept in case you install Kuruf again.
es.TeclasConservar=Para conservar tus datos, aprieta Enter o la letra N. Para borrarlos, aprieta la letra S.
en.TeclasConservar=To keep your data, press Enter or the letter N. To delete it, press the letter Y.

[Code]
const
  URL_DONACIONES = '{#UrlDonaciones}';
#ifdef NvdaExe
  NVDA_EXE = '{#NvdaExe}';
#else
  NVDA_EXE = '';
#endif

  TECLA_CONTROL = 17;
  TECLA_F5 = 116;
  TECLA_F6 = 117;
  SAPI_ASINCRONO = 1;
  SAPI_INTERRUMPIR = 2;
  RETRASO_NVDA = 700;   { ms: NVDA lee primero el foco y después la explicación de la página }
  WM_QUERYENDSESSION = $0011;
  WM_ENDSESSION = $0016;
  ENDSESSION_CLOSEAPP = 1;

{ ------------------------------------------------------------------ voz }

function nvdaController_testIfRunning: Integer;
external 'nvdaController_testIfRunning@files:nvdaControllerClient.dll stdcall delayload';
function nvdaController_speakText(Texto: String): Integer;
external 'nvdaController_speakText@files:nvdaControllerClient.dll stdcall delayload';
function nvdaController_cancelSpeech: Integer;
external 'nvdaController_cancelSpeech@files:nvdaControllerClient.dll stdcall delayload';

function SetTimer(hWnd: HWND; nIDEvent: UINT_PTR; uElapse: UINT; lpTimerFunc: NativeInt): UINT_PTR;
external 'SetTimer@user32.dll stdcall';
function KillTimer(hWnd: HWND; nIDEvent: UINT_PTR): BOOL;
external 'KillTimer@user32.dll stdcall';
function MilisegundosDesdeInicio: DWORD;
external 'GetTickCount@kernel32.dll stdcall';

var
  PaginaLicencia, PaginaPermisos, PaginaPrivacidad, PaginaCopia, PaginaSinLector: TWizardPage;
  AceptoLicencia, AceptoPermisos, SinCasilla: TNewCheckBox;
  VisorLicencia, VisorPermisos, VisorPrivacidad: TRichEditViewer;
  OpcionNvda, OpcionNarrador, OpcionSeguir: TNewRadioButton;
  PaginaTipo: TWizardPage;
  OpcionLiviana, OpcionCompleta: TNewRadioButton;
  PaginaCodigo: TInputQueryWizardPage;
  BotonDonar, BotonRepetir: TNewButton;
  ListaIdiomas: TNewListBox;

  Voz: Variant;
  HayVoz: Boolean;
  Lector: String;          { 'nvda', 'jaws', 'narrador' o '' (sin lector: habla SAPI) }
  Ultimo: String;          { lo último que se dijo, para F5 }
  Temporizador: UINT_PTR;
  PaginaHora: DWORD;
  PaginaPendiente: Boolean;
  TextoPendiente: String;
  ControlAnterior: TWinControl;
  EstadoAnterior: String;
  KurufCerrado: Boolean;   { 0.2.9: el instalador cerró Kuruf y lo vuelve a abrir }

function SinAmpersand(Texto: String): String;
begin
  Result := Texto;
  StringChangeEx(Result, '&', '', True);
end;

function Msg(Nombre: String): String;
begin
  Result := CustomMessage(Nombre);
end;

function Msg1(Nombre, Dato: String): String;
begin
  Result := FmtMessage(CustomMessage(Nombre), [Dato]);
end;

function ProcesoActivo(Nombre: String): Boolean;
var
  Localizador, Servicio, Lista: Variant;
begin
  Result := False;
  try
    Localizador := CreateOleObject('WbemScripting.SWbemLocator');
    Servicio := Localizador.ConnectServer('.', 'root\CIMV2');
    Lista := Servicio.ExecQuery('SELECT ProcessId FROM Win32_Process WHERE Name = ''' + Nombre + '''');
    Result := Lista.Count > 0;
  except
    Result := False;
  end;
end;

function NvdaFunciona: Boolean;
begin
  Result := False;
  try
    Result := nvdaController_testIfRunning = 0;
  except
    Result := False;
  end;
end;

procedure DetectarLector;
begin
  if NvdaFunciona then
    Lector := 'nvda'
  else if FindWindowByClassName('JFWUI2') <> 0 then
    Lector := 'jaws'
  else if ProcesoActivo('Narrator.exe') then
    Lector := 'narrador'
  else
    Lector := '';
end;

{ Busca una voz del idioma (va en hexadecimal: 80A México, C0A España, 409 Estados Unidos...).
  Código de idioma: $0A español, $09 inglés. }
procedure ElegirVozDelIdioma(Codigo: Integer);
var
  Voces, Token: Variant;
  I: Integer;
  Idioma: String;
begin
  try
    Voces := Voz.GetVoices('', '');
    for I := 0 to Voces.Count - 1 do
    begin
      Token := Voces.Item(I);
      Idioma := Token.GetAttribute('Language');
      if Pos(';', Idioma) > 0 then
        Idioma := Copy(Idioma, 1, Pos(';', Idioma) - 1);
      if (StrToIntDef('$' + Idioma, 0) and $3FF) = Codigo then
      begin
        Voz.Voice := Token;
        exit;
      end;
    end;
  except
    { Si no se puede elegir, queda la voz por defecto de Windows. }
  end;
end;

procedure IniciarVoz;
begin
  HayVoz := False;
  try
    Voz := CreateOleObject('SAPI.SpVoice');
    HayVoz := True;
    if ActiveLanguage = 'en' then
      ElegirVozDelIdioma($09)
    else
      ElegirVozDelIdioma($0A);
  except
    HayVoz := False;
  end;
end;

procedure DecirConSapi(Texto: String; Interrumpir, Esperar: Boolean);
var
  Banderas: Integer;
begin
  if not HayVoz then
    exit;
  Banderas := 0;
  if not Esperar then
    Banderas := SAPI_ASINCRONO;
  if Interrumpir then
    Banderas := Banderas or SAPI_INTERRUMPIR;
  try
    Voz.Speak(Texto, Banderas);
  except
  end;
end;

procedure Decir(Texto: String; Interrumpir: Boolean);
var
  Jaws: Variant;
begin
  if Texto = '' then
    exit;
  if Lector = 'nvda' then
  begin
    try
      if Interrumpir then
        nvdaController_cancelSpeech;
      { Si NVDA todavía no arranca (o se cerró), habla la voz de Windows. }
      if nvdaController_speakText(Texto) <> 0 then
        DecirConSapi(Texto, Interrumpir, False);
    except
      DecirConSapi(Texto, Interrumpir, False);
    end;
  end
  else if Lector = 'jaws' then
  begin
    try
      Jaws := CreateOleObject('FreedomSci.JawsApi');
      Jaws.SayString(Texto, Interrumpir);
    except
      DecirConSapi(Texto, Interrumpir, False);
    end;
  end
  else if Lector = 'narrador' then
  begin
    { El Narrador ya lee el instalador: no se habla encima (F5 sí repite). }
  end
  else
    DecirConSapi(Texto, Interrumpir, False);
end;

{ Lo principal que se dice: queda guardado para repetirlo con F5. }
procedure Hablar(Texto: String);
begin
  Ultimo := Texto;
  Decir(Texto, True);
end;

procedure Repetir;
begin
  if Ultimo = '' then
    Ultimo := Msg('NadaDicho');
  if Lector = 'narrador' then
    DecirConSapi(Ultimo, True, False)
  else
    Decir(Ultimo, True);
end;

procedure Callar;
begin
  if Lector = 'nvda' then
    try
      nvdaController_cancelSpeech;
    except
    end;
  DecirConSapi('', True, False);
end;

{ MsgBox que además se dice en voz alta, con las teclas para responder. }
function Avisar(Texto: String; Tipo: TMsgBoxType; Botones: Integer): Integer;
begin
  if (Botones and $F) = MB_YESNO then
    Hablar(Texto + ' ' + Msg('TeclasSiNo'))
  else
    Hablar(Texto + ' ' + Msg('TeclaSeguir'));
  Result := MsgBox(Texto, Tipo, Botones);
end;

{ ------------------------------------------------ versión instalada (0.2.8) }

const
  CLAVE_DESINSTALAR = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{B8E2C9A4-5D0F-4A7E-9C1B-3F6A2D8E7C10}_is1';

{ La versión de Kuruf ya instalada (por el mismo AppId), o '' si no hay. }
function VersionInstalada: String;
begin
  Result := '';
  if not RegQueryStringValue(HKEY_CURRENT_USER, CLAVE_DESINSTALAR, 'DisplayVersion', Result) then
    if not RegQueryStringValue(HKEY_LOCAL_MACHINE, CLAVE_DESINSTALAR, 'DisplayVersion', Result) then
      Result := '';
end;

{ Compara dos versiones como 0.2.8 y 0.2.10: -1 si A es más antigua, 0 si son iguales, 1 si es más nueva. }
function CompararVersiones(A, B: String): Integer;
var
  NA, NB, PA, PB: Integer;
begin
  Result := 0;
  while (A <> '') or (B <> '') do
  begin
    PA := Pos('.', A);
    if PA = 0 then PA := Length(A) + 1;
    PB := Pos('.', B);
    if PB = 0 then PB := Length(B) + 1;
    NA := StrToIntDef(Copy(A, 1, PA - 1), 0);
    NB := StrToIntDef(Copy(B, 1, PB - 1), 0);
    if NA < NB then begin Result := -1; exit; end;
    if NA > NB then begin Result := 1; exit; end;
    Delete(A, 1, PA);
    Delete(B, 1, PB);
  end;
end;

{ Al abrir: si Kuruf ya está instalado, lo dice y ofrece reparar, actualizar o salir.
  Devuelve False si la persona eligió salir. En silencio (actualización automática) no pregunta. }
function RevisarVersionInstalada: Boolean;
var
  Instalada, Texto: String;
  Comparacion: Integer;
begin
  Result := True;
  if WizardSilent then
    exit;
  Instalada := VersionInstalada;
  if Instalada = '' then
    exit;
  Comparacion := CompararVersiones(Instalada, '{#AppVersion}');
  if Comparacion = 0 then
  begin
    Texto := FmtMessage(Msg('YaInstalada'), ['{#AppVersion}']);
    Hablar(Texto + ' ' + Msg('TeclasReparar'));
    Result := TaskDialogMsgBox(Msg('YaInstaladaTitulo'), Texto, mbInformation, MB_YESNO, [Msg('BotonReparar'), Msg('BotonSalir')], 0) = IDYES;
  end
  else if Comparacion < 0 then
  begin
    Texto := FmtMessage(Msg('Actualizar'), [Instalada, '{#AppVersion}']);
    Hablar(Texto + ' ' + Msg('TeclasActualizar'));
    Result := TaskDialogMsgBox(Msg('ActualizarTitulo'), Texto, mbInformation, MB_YESNO, [FmtMessage(Msg('BotonActualizar'), ['{#AppVersion}']), Msg('BotonSalir')], 0) = IDYES;
  end
  else
  begin
    Texto := FmtMessage(Msg('MasNueva'), [Instalada, '{#AppVersion}']);
    Hablar(Texto + ' ' + Msg('TeclasMasNueva'));
    Result := TaskDialogMsgBox(Msg('MasNuevaTitulo'), Texto, mbConfirmation, MB_YESNO or MB_DEFBUTTON2, [Msg('BotonInstalarAntigua'), Msg('BotonSalir')], 0) = IDYES;
  end;
  Callar;
end;

{ [Run]: volver a abrir Kuruf después de una actualización automática (/REABRIR=1). }
function DebeReabrir: Boolean;
begin
  { 0.2.9: también si el instalador cerró Kuruf (ver CerrarKuruf). }
  Result := (ExpandConstant('{param:REABRIR|0}') = '1') or KurufCerrado;
end;

{ ------------------------------------------- idioma ya elegido (0.2.9) }

{ El idioma que ya se usaba: el de Kuruf (config.ini) o el del instalador anterior. '' si no hay. }
function IdiomaAnterior: String;
begin
  Result := '';
  if VersionInstalada = '' then
    exit;
  Result := Lowercase(Trim(GetIniString('general', 'idioma', '',
    ExpandConstant('{userappdata}\Kuruf\config.ini'))));
  if (Result <> 'es') and (Result <> 'en') then
    if not RegQueryStringValue(HKEY_CURRENT_USER, CLAVE_DESINSTALAR, 'Inno Setup: Language', Result) then
      Result := '';
  if (Result <> 'es') and (Result <> 'en') then
    Result := '';
end;

{ ------------------------------------------- cerrar Kuruf abierto (0.2.9) }

{ Si Kuruf está abierto, se cierra como lo hace Windows al apagar (WM_QUERYENDSESSION y
  WM_ENDSESSION con ENDSESSION_CLOSEAPP): Kuruf se despide y se cierra bien. Así no aparece
  la pantalla de "cerrar aplicaciones". Devuelve True si quedó cerrado. }
function CerrarKuruf: Boolean;
var
  Ventana: HWND;
  Intentos: Integer;
begin
  Result := False;
  if not ProcesoActivo('Kuruf.exe') then
    exit;
  Ventana := FindWindowByWindowName('Kuruf');
  if Ventana = 0 then
    exit;
  Hablar(Msg('CierroKuruf'));
  SendMessage(Ventana, WM_QUERYENDSESSION, 0, ENDSESSION_CLOSEAPP);
  SendMessage(Ventana, WM_ENDSESSION, 1, ENDSESSION_CLOSEAPP);
  for Intentos := 1 to 40 do
  begin
    if not ProcesoActivo('Kuruf.exe') then
    begin
      Result := True;
      exit;
    end;
    Sleep(250);
  end;
end;

function PrepareToInstall(var NecesitaReiniciar: Boolean): String;
begin
  Result := '';
  { En la actualización automática, Kuruf ya se cerró solo. }
  if WizardSilent then
    exit;
  KurufCerrado := CerrarKuruf;
end;

{ ------------------------------------------------------- idioma (0.2.4) }

procedure AlCambiarIdioma(Sender: TObject);
begin
  { Sin lector de pantalla, se dice la opción al moverse con las flechas. }
  if (Lector = '') and (ListaIdiomas.ItemIndex >= 0) then
    DecirConSapi(ListaIdiomas.Items[ListaIdiomas.ItemIndex], True, False);
end;

{ Ventana propia para elegir el idioma, que también se lee en voz alta.
  Devuelve 'es', 'en', o '' si se cerró. }
function ElegirIdioma: String;
var
  Forma: TSetupForm;
  Texto: TNewStaticText;
  Aceptar, Salir: TNewButton;
  Ancho: Integer;
begin
  Result := '';
  Forma := CreateCustomForm(360, 170, { 0.2.8: Inno 7 ya lo escala } False, True);
  try
    Forma.Caption := Msg('IdiomaTitulo');
    Texto := TNewStaticText.Create(Forma);
    Texto.Parent := Forma;
    Texto.Left := ScaleX(10);
    Texto.Top := ScaleY(10);
    Texto.Width := Forma.ClientWidth - ScaleX(20);
    Texto.WordWrap := True;
    Texto.Caption := Msg('IdiomaTexto');

    ListaIdiomas := TNewListBox.Create(Forma);
    ListaIdiomas.Parent := Forma;
    ListaIdiomas.Left := ScaleX(10);
    ListaIdiomas.Top := Texto.Top + Texto.Height + ScaleY(10);
    ListaIdiomas.Width := Forma.ClientWidth - ScaleX(20);
    ListaIdiomas.Height := ScaleY(50);
    ListaIdiomas.Items.Add('Español');
    ListaIdiomas.Items.Add('English');
    ListaIdiomas.ItemIndex := 0;  { español, elegido por defecto }
    ListaIdiomas.OnClick := @AlCambiarIdioma;

    Aceptar := TNewButton.Create(Forma);
    Aceptar.Parent := Forma;
    Aceptar.Caption := Msg('IdiomaAceptar');
    Aceptar.ModalResult := mrOk;
    Aceptar.Default := True;
    Salir := TNewButton.Create(Forma);
    Salir.Parent := Forma;
    Salir.Caption := Msg('IdiomaSalir');
    Salir.ModalResult := mrCancel;
    Salir.Cancel := True;
    Ancho := Forma.CalculateButtonWidth([Aceptar.Caption, Salir.Caption]);
    Aceptar.Width := Ancho;
    Salir.Width := Ancho;
    Aceptar.Height := ScaleY(23);
    Salir.Height := ScaleY(23);
    Aceptar.Top := Forma.ClientHeight - ScaleY(23 + 10);
    Salir.Top := Aceptar.Top;
    Salir.Left := Forma.ClientWidth - Ancho - ScaleX(10);
    Aceptar.Left := Salir.Left - Ancho - ScaleX(6);

    Forma.ActiveControl := ListaIdiomas;
    { Con NVDA, sin interrumpir: NVDA dice primero la ventana y el foco. }
    Ultimo := Msg('IdiomaHablado');
    Decir(Ultimo, Lector <> 'nvda');
    if Forma.ShowModal() = mrOk then
    begin
      if ListaIdiomas.ItemIndex = 1 then
        Result := 'en'
      else
        Result := 'es';
    end;
  finally
    ListaIdiomas := nil;
    Forma.Free();
  end;
end;

{ ------------------------------------------------------- qué decir }

function EstadoCasilla(Marcada: Boolean): String;
begin
  if Marcada then
    Result := Msg('Marcada')
  else
    Result := Msg('SinMarcar');
end;

function DescribirLista(Lista: TNewCheckListBox): String;
var
  I: Integer;
begin
  Result := '';
  for I := 0 to Lista.Items.Count - 1 do
    Result := Result + SinAmpersand(Lista.ItemCaption[I]) + ', ' + EstadoCasilla(Lista.Checked[I]) + '. ';
end;

function TextoDePagina(Pagina: Integer): String;
var
  Tareas: String;
begin
  Result := '';
  if Pagina = wpWelcome then
    Result := Msg1('HablaBienvenida', '{#AppVersion}')
  else if (PaginaSinLector <> nil) and (Pagina = PaginaSinLector.ID) then
    Result := Msg('HablaSinLector')
  else if Pagina = PaginaLicencia.ID then
    Result := Msg('HablaLicencia')
  else if Pagina = PaginaPermisos.ID then
    Result := Msg('HablaPermisos')
  else if Pagina = PaginaPrivacidad.ID then
    Result := Msg('HablaPrivacidad')
  else if Pagina = PaginaCopia.ID then
    Result := Msg('HablaCopia')
  else if Pagina = wpSelectDir then
    Result := Msg1('HablaCarpeta', WizardDirValue)
  else if Pagina = wpSelectTasks then
  begin
    Tareas := DescribirLista(WizardForm.TasksList);
    Result := FmtMessage(Msg('HablaAccesos'), [Tareas]);
  end
  else if (PaginaTipo <> nil) and (Pagina = PaginaTipo.ID) then
  begin
    if OpcionCompleta.Checked then
      Tareas := Msg('TipoCompleta')
    else
      Tareas := Msg('TipoLiviana');
    Result := Msg1('HablaTipo', Tareas);
  end
  else if Pagina = PaginaCodigo.ID then
    Result := Msg('HablaCodigo')
  else if Pagina = wpReady then
    Result := Msg('HablaListo')
  else if Pagina = wpPreparing then
    Result := Msg('HablaPreparando') + ' ' + WizardForm.PreparingLabel.Caption
  else if Pagina = wpInstalling then
    Result := Msg('HablaInstalando')
  else if Pagina = wpFinished then
    Result := Msg1('HablaFinal', EstadoCasilla(WizardForm.RunList.Checked[0]));
end;

{ El texto completo de la página, para F6. }
function TextoCompleto: String;
var
  Pagina: Integer;
begin
  Pagina := WizardForm.CurPageID;
  if Pagina = PaginaLicencia.ID then
    Result := VisorLicencia.Text
  else if Pagina = PaginaPermisos.ID then
    Result := VisorPermisos.Text
  else if Pagina = PaginaPrivacidad.ID then
    Result := VisorPrivacidad.Text
  else if Pagina = wpReady then
    Result := WizardForm.ReadyMemo.Text
  else
    Result := TextoDePagina(Pagina);
end;

{ Sin lector de pantalla, se dice lo que tiene el foco. }
function DescribirControl(C: TWinControl; SoloEstado: Boolean): String;
var
  Lista: TNewCheckListBox;
begin
  Result := '';
  if C = nil then
    exit;
  if C is TNewCheckBox then
  begin
    if SoloEstado then
      Result := EstadoCasilla(TNewCheckBox(C).Checked)
    else
      Result := FmtMessage(Msg('FocoCasilla'), [SinAmpersand(TNewCheckBox(C).Caption),
        EstadoCasilla(TNewCheckBox(C).Checked)]);
  end
  else if C is TNewRadioButton then
    Result := Msg1('FocoOpcion', SinAmpersand(TNewRadioButton(C).Caption))
  else if C is TNewCheckListBox then
  begin
    Lista := TNewCheckListBox(C);
    if Lista.ItemIndex >= 0 then
      Result := FmtMessage(Msg('FocoItem'), [SinAmpersand(Lista.ItemCaption[Lista.ItemIndex]),
        EstadoCasilla(Lista.Checked[Lista.ItemIndex])]);
  end
  else if C is TRichEditViewer then
    Result := Msg('FocoTexto')
  else if C is TNewMemo then
    Result := Msg('FocoResumen')
  else if C = WizardForm.DirEdit then
    Result := Msg1('FocoCarpeta', WizardForm.DirEdit.Text)
  else if C = PaginaCodigo.Edits[0] then
    Result := Msg('FocoCodigo')
  else if C is TNewButton then
    Result := Msg1('FocoBoton', SinAmpersand(TNewButton(C).Caption));
end;

function EstadoDe(C: TWinControl): String;
begin
  Result := '';
  if C = nil then
    exit;
  if C is TNewCheckBox then
    Result := EstadoCasilla(TNewCheckBox(C).Checked)
  else if C is TNewCheckListBox then
  begin
    Result := IntToStr(TNewCheckListBox(C).ItemIndex);
    if TNewCheckListBox(C).ItemIndex >= 0 then
      Result := Result + EstadoCasilla(TNewCheckListBox(C).Checked[TNewCheckListBox(C).ItemIndex]);
  end;
end;

procedure AlTemporizador(Arg1: HWND; Arg2: UINT; Arg3: UINT_PTR; Arg4: DWORD);
var
  C: TWinControl;
  Estado: String;
  Retraso: DWORD;
begin
  if WizardForm = nil then
    exit;
  Retraso := 0;
  if Lector = 'nvda' then
    Retraso := RETRASO_NVDA;
  if PaginaPendiente and (MilisegundosDesdeInicio - PaginaHora >= Retraso) then
  begin
    PaginaPendiente := False;
    Ultimo := TextoPendiente;
    { Con NVDA no se interrumpe: NVDA acaba de leer el foco. }
    Decir(TextoPendiente, Lector <> 'nvda');
  end;
  if Lector <> '' then
    exit;  { un lector de pantalla ya lee el foco }
  C := WizardForm.ActiveControl;
  Estado := EstadoDe(C);
  if (C <> ControlAnterior) or (Estado <> EstadoAnterior) then
  begin
    { Justo después de cambiar de página no se lee el foco: ya se dijo la página. }
    if MilisegundosDesdeInicio - PaginaHora > 800 then
      Decir(DescribirControl(C, (C = ControlAnterior) and (C is TNewCheckBox)), True);
    ControlAnterior := C;
    EstadoAnterior := Estado;
  end;
end;

procedure AlApretarTecla(Sender: TObject; var Key: Word; Shift: TShiftState);
begin
  if Key = TECLA_F5 then
  begin
    Repetir;
    Key := 0;
  end
  else if Key = TECLA_F6 then
  begin
    Hablar(TextoCompleto);
    Key := 0;
  end
  else if (Key = TECLA_CONTROL) and (Shift = [ssCtrl]) then
    Callar;
end;

procedure AlRepetir(Sender: TObject);
begin
  Repetir;
end;

{ ------------------------------------------------------- páginas }

function CargarTexto(Nombre: String): AnsiString;
var
  Texto: AnsiString;
begin
  ExtractTemporaryFile(Nombre);
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + Nombre, Texto) then
    Texto := '';
  Result := Texto;
end;

{ Página con un texto largo (RTF, se lee con NVDA y con F6) y, si se pide, una casilla. }
function PaginaConTexto(Despues: Integer; Titulo, Descripcion, ArchivoRtf, TextoCasilla: String;
  var Casilla: TNewCheckBox; var Visor: TRichEditViewer): TWizardPage;
var
  Pagina: TWizardPage;
  AltoCasilla: Integer;
begin
  Pagina := CreateCustomPage(Despues, Titulo, Descripcion);
  AltoCasilla := 0;
  if TextoCasilla <> '' then
    AltoCasilla := ScaleY(28);
  Visor := TRichEditViewer.Create(Pagina);
  Visor.Parent := Pagina.Surface;
  Visor.Left := 0;
  Visor.Top := 0;
  Visor.Width := Pagina.SurfaceWidth;
  Visor.Height := Pagina.SurfaceHeight - AltoCasilla;
  Visor.ScrollBars := ssVertical;
  Visor.ReadOnly := True;
  Visor.TabStop := True;
  Visor.RTFText := CargarTexto(ArchivoRtf);
  if TextoCasilla <> '' then
  begin
    Casilla := TNewCheckBox.Create(Pagina);
    Casilla.Parent := Pagina.Surface;
    Casilla.Left := 0;
    Casilla.Top := Pagina.SurfaceHeight - ScaleY(22);
    Casilla.Width := Pagina.SurfaceWidth;
    Casilla.Height := ScaleY(20);
    Casilla.Caption := TextoCasilla;
    Casilla.Checked := False;
  end;
  Result := Pagina;
end;

function NuevaOpcion(Pagina: TWizardPage; Texto: String; Arriba: Integer): TNewRadioButton;
begin
  Result := TNewRadioButton.Create(Pagina);
  Result.Parent := Pagina.Surface;
  Result.Left := 0;
  Result.Top := Arriba;
  Result.Width := Pagina.SurfaceWidth;
  Result.Height := ScaleY(20);
  Result.Caption := Texto;
end;

procedure CrearPaginaSinLector;
var
  Texto: TNewStaticText;
  Arriba: Integer;
begin
  PaginaSinLector := CreateCustomPage(wpWelcome, Msg('SinLectorTitulo'), Msg('SinLectorDescripcion'));
  Texto := TNewStaticText.Create(PaginaSinLector);
  Texto.Parent := PaginaSinLector.Surface;
  Texto.Width := PaginaSinLector.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := Msg('SinLectorTexto');
  Arriba := Texto.Top + Texto.Height + ScaleY(12);
  if NVDA_EXE <> '' then
  begin
    OpcionNvda := NuevaOpcion(PaginaSinLector, Msg('OpcionNvda'), Arriba);
    Arriba := Arriba + ScaleY(26);
  end;
  OpcionNarrador := NuevaOpcion(PaginaSinLector, Msg('OpcionNarrador'), Arriba);
  Arriba := Arriba + ScaleY(26);
  OpcionSeguir := NuevaOpcion(PaginaSinLector, Msg('OpcionSeguir'), Arriba);
  if OpcionNvda <> nil then
    OpcionNvda.Checked := True
  else
    OpcionNarrador.Checked := True;
end;

procedure AbrirNvda;
var
  Codigo: Integer;
begin
  DecirConSapi(Msg('AbrirNvda'), True, True);
  ExtractTemporaryFile(NVDA_EXE);
  if not Exec(ExpandConstant('{tmp}\') + NVDA_EXE, '', '', SW_SHOWNORMAL, ewNoWait, Codigo) then
    Avisar(Msg('NoNvda'), mbError, MB_OK)
  else
    Lector := 'nvda';  { desde ahora se habla por NVDA (si todavía no arranca, se usa la voz de Windows) }
end;

procedure ActivarNarrador;
var
  Codigo: Integer;
begin
  DecirConSapi(Msg('ActivarNarrador'), True, True);
  if Exec(ExpandConstant('{sysnative}\Narrator.exe'), '', '', SW_SHOWNORMAL, ewNoWait, Codigo) then
    Lector := 'narrador'
  else
    Avisar(Msg('NoNarrador'), mbError, MB_OK);
end;

procedure GuardarCopia(Sender: TObject);
var
  Carpeta: String;
  Ok: Boolean;
begin
  Carpeta := ExpandConstant('{userdocs}\Kuruf');
  ForceDirectories(Carpeta);
  ExtractTemporaryFile('licencia.txt');
  ExtractTemporaryFile('permisos.txt');
  ExtractTemporaryFile('privacidad.txt');
  Ok := CopyFile(ExpandConstant('{tmp}\licencia.txt'), Carpeta + '\Licencia GPL 2 o posterior.txt', False);
  Ok := CopyFile(ExpandConstant('{tmp}\permisos.txt'), Carpeta + '\Permisos de Kuruf.txt', False) and Ok;
  Ok := CopyFile(ExpandConstant('{tmp}\privacidad.txt'), Carpeta + '\Politica de privacidad.txt', False) and Ok;
  if Ok then
    Avisar(Msg('CopiaGuardada'), mbInformation, MB_OK)
  else
    Avisar(Msg1('CopiaError', Carpeta), mbError, MB_OK);
end;

procedure Donar(Sender: TObject);
var
  Codigo: Integer;
begin
  if URL_DONACIONES = '' then
    Avisar(Msg('SinDonaciones'), mbInformation, MB_OK)
  else
    ShellExec('open', URL_DONACIONES, '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
end;

function InitializeSetup: Boolean;
var
  Idioma: String;
  Codigo: Integer;
begin
  Result := True;
  IniciarVoz;
  DetectarLector;
  { 0.2.4: lo primero es elegir el idioma (salvo que ya venga /LANG=, o sea silenciosa).
    0.2.9: al actualizar no se pregunta: se usa el que ya estaba elegido. }
  if (ExpandConstant('{param:LANG|}') = '') and not WizardSilent then
  begin
    Idioma := IdiomaAnterior;
    if Idioma = '' then
      Idioma := ElegirIdioma;
    if Idioma = '' then
    begin
      Result := False;  { cerró la ventana de idioma: no se instala }
      exit;
    end;
    if Idioma <> ActiveLanguage then
    begin
      { El idioma de los textos se elige al abrir: se vuelve a abrir el instalador en inglés. }
      Callar;
      if Exec(ExpandConstant('{srcexe}'), '/LANG=' + Idioma, '', SW_SHOWNORMAL, ewNoWait, Codigo) then
      begin
        Result := False;
        exit;
      end;
    end;
  end;
  { 0.2.8: si ya está instalado, decir qué versión y ofrecer reparar, actualizar o salir. }
  if not RevisarVersionInstalada then
  begin
    Result := False;
    exit;
  end;
  if Lector = '' then
    DecirConSapi(Msg('Abriendo'), True, False);
end;

procedure InitializeWizard;
var
  Texto: TNewStaticText;
  Boton: TNewButton;
begin
  CrearPaginaSinLector;
  PaginaLicencia := PaginaConTexto(PaginaSinLector.ID, Msg('LicenciaTitulo'), Msg('LicenciaDescripcion'),
    'licencia.rtf', Msg('AceptoLicencia'), AceptoLicencia, VisorLicencia);
  PaginaPermisos := PaginaConTexto(PaginaLicencia.ID, Msg('PermisosTitulo'), Msg('PermisosDescripcion'),
    'permisos.rtf', Msg('AceptoPermisos'), AceptoPermisos, VisorPermisos);
  PaginaPrivacidad := PaginaConTexto(PaginaPermisos.ID, Msg('PrivacidadTitulo'), Msg('PrivacidadDescripcion'),
    'privacidad.rtf', '', SinCasilla, VisorPrivacidad);

  PaginaCopia := CreateCustomPage(PaginaPrivacidad.ID, Msg('CopiaTitulo'), Msg('CopiaDescripcion'));
  Texto := TNewStaticText.Create(PaginaCopia);
  Texto.Parent := PaginaCopia.Surface;
  Texto.Width := PaginaCopia.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := Msg('CopiaTexto');
  Boton := TNewButton.Create(PaginaCopia);
  Boton.Parent := PaginaCopia.Surface;
  Boton.Top := Texto.Top + Texto.Height + ScaleY(12);
  Boton.Width := ScaleX(300);
  Boton.Height := ScaleY(26);
  Boton.Caption := Msg('CopiaBoton');
  Boton.OnClick := @GuardarCopia;

  PaginaTipo := CreateCustomPage(wpSelectTasks, Msg('TipoTitulo'), Msg('TipoDescripcion'));
  Texto := TNewStaticText.Create(PaginaTipo);
  Texto.Parent := PaginaTipo.Surface;
  Texto.Width := PaginaTipo.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := Msg('TipoTexto');
  OpcionLiviana := NuevaOpcion(PaginaTipo, Msg('OpcionLiviana'), Texto.Top + Texto.Height + ScaleY(12));
  OpcionCompleta := NuevaOpcion(PaginaTipo, Msg('OpcionCompleta'), OpcionLiviana.Top + ScaleY(26));
  OpcionLiviana.Checked := True;

  PaginaCodigo := CreateInputQueryPage(PaginaTipo.ID, Msg('CodigoTitulo'), Msg('CodigoDescripcion'),
    Msg('CodigoTexto'));
  PaginaCodigo.Add(Msg('CodigoCampo'), False);

  BotonDonar := TNewButton.Create(WizardForm);
  BotonDonar.Parent := WizardForm.FinishedPage;
  BotonDonar.Caption := Msg('BotonDonar');
  BotonDonar.Width := ScaleX(200);
  BotonDonar.Height := ScaleY(26);
  BotonDonar.Left := WizardForm.FinishedLabel.Left;
  BotonDonar.Top := WizardForm.FinishedPage.Height - BotonDonar.Height - ScaleY(12);
  BotonDonar.OnClick := @Donar;

  { Botón para repetir, abajo a la izquierda (lo mismo que F5). }
  BotonRepetir := TNewButton.Create(WizardForm);
  BotonRepetir.Parent := WizardForm;
  BotonRepetir.Caption := Msg('BotonRepetir');
  BotonRepetir.Width := ScaleX(110);
  BotonRepetir.Height := WizardForm.CancelButton.Height;
  BotonRepetir.Top := WizardForm.CancelButton.Top;
  BotonRepetir.Left := WizardForm.ClientWidth - WizardForm.CancelButton.Left - WizardForm.CancelButton.Width;
  BotonRepetir.OnClick := @AlRepetir;

  WizardForm.KeyPreview := True;
  WizardForm.OnKeyDown := @AlApretarTecla;
  Temporizador := SetTimer(0, 0, 150, CreateCallback(@AlTemporizador));
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if PageID = PaginaSinLector.ID then
  begin
    DetectarLector;
    Result := Lector <> '';
  end;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  { 0.2.9: si el instalador cerró Kuruf, ya lo volvió a abrir: no se abre otra vez. }
  if (CurPageID = wpFinished) and KurufCerrado and (WizardForm.RunList.Items.Count > 0) then
    WizardForm.RunList.Checked[0] := False;
  if CurPageID = wpSelectTasks then
    WizardForm.SelectTasksLabel.Caption := Msg('SelectTasks');
  if CurPageID <> wpWelcome then
    DetectarLector;  { pudo empezar NVDA o el Narrador durante la instalación }
  TextoPendiente := TextoDePagina(CurPageID);
  PaginaHora := MilisegundosDesdeInicio;
  PaginaPendiente := TextoPendiente <> '';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  { 0.2.7: en la instalación silenciosa (/SILENT o /VERYSILENT) nadie puede marcar las casillas:
    antes el aviso de la licencia quedaba esperando en una ventana oculta y la instalación no
    terminaba nunca. En silencio se sigue sin preguntar y sin abrir NVDA ni el Narrador
    (igual que Inno Setup hace con su propia página de licencia). }
  if WizardSilent then
    exit;
  if CurPageID = PaginaSinLector.ID then
  begin
    if (OpcionNvda <> nil) and OpcionNvda.Checked then
      AbrirNvda
    else if OpcionNarrador.Checked then
      ActivarNarrador;
  end
  else if (CurPageID = PaginaLicencia.ID) and not AceptoLicencia.Checked then
  begin
    Avisar(Msg('FaltaLicencia'), mbError, MB_OK);
    Result := False;
  end
  else if (CurPageID = PaginaPermisos.ID) and not AceptoPermisos.Checked then
  begin
    Avisar(Msg('FaltaPermisos'), mbError, MB_OK);
    Result := False;
  end;
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  Confirm := False;
  Cancel := Avisar(Msg('Salir'), mbConfirmation, MB_YESNO) = IDYES;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo, Archivo: String;
  Resultado: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  { 0.2.5: el inicio automático pasa del nombre viejo (AsistenteVozAccesible) al nuevo
    (Kuruf), apuntando a Kuruf.exe, sin dejar la entrada vieja repetida. }
  if RegValueExists(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
       'AsistenteVozAccesible') then
  begin
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
      'AsistenteVozAccesible');
    RegWriteStringValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
      'Kuruf', '"' + ExpandConstant('{app}\Kuruf.exe') + '"');
  end
  else if RegValueExists(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Kuruf') then
    RegWriteStringValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
      'Kuruf', '"' + ExpandConstant('{app}\Kuruf.exe') + '"');
  { Tipo de instalación: Kuruf lo lee al iniciar y borra el archivo. }
  Archivo := ExpandConstant('{userappdata}\Kuruf\instalacion.txt');
  ForceDirectories(ExtractFileDir(Archivo));
  if OpcionCompleta.Checked then
    SaveStringToFile(Archivo, 'completa', False)
  else
    SaveStringToFile(Archivo, 'liviana', False);
  { 0.2.4: el idioma elegido ("es" o "en"); Kuruf lo pasa a config.ini y borra el archivo. }
  SaveStringToFile(ExpandConstant('{userappdata}\Kuruf\idioma.txt'), ActiveLanguage, False);
  Codigo := Trim(PaginaCodigo.Values[0]);
  if Codigo = '' then
    exit;
  { El mismo programa revisa la firma del código, sin internet. }
  if Exec(ExpandConstant('{app}\Kuruf.exe'), '--verificar-codigo "' + Codigo + '"', '',
          SW_HIDE, ewWaitUntilTerminated, Resultado) and (Resultado = 0) then
  begin
    Archivo := ExpandConstant('{userappdata}\Kuruf\codigo-instalador.txt');
    ForceDirectories(ExtractFileDir(Archivo));
    SaveStringToFile(Archivo, Codigo, False);
  end
  else
    Avisar(Msg('CodigoMalo'), mbInformation, MB_OK);
end;

procedure DeinitializeSetup;
begin
  if Temporizador <> 0 then
    KillTimer(0, Temporizador);
  Temporizador := 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Datos: String;
begin
  if CurUninstallStep <> usPostUninstall then
    exit;
  { El inicio automático apunta al programa que se acaba de borrar (nombre nuevo y viejo). }
  RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Kuruf');
  RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
    'AsistenteVozAccesible');
  { Solo se ofrece borrar los datos de Kuruf. La carpeta vieja (AsistenteVoz), si existe, no se toca.
    0.2.7: en modo silencioso (/SILENT o /VERYSILENT) NUNCA se borran los datos ni se pregunta:
    con /SUPPRESSMSGBOXES Inno Setup contestaba solo la pregunta y borraba la carpeta. Solo se borran
    si la persona elige "Sí" en la pregunta del desinstalador normal, que empieza en "No". }
  if UninstallSilent then
    exit;
  Datos := ExpandConstant('{userappdata}\Kuruf');
  if not DirExists(Datos) then
    exit;
  { La pregunta se dice en voz alta con la voz de Windows, salvo que NVDA ya esté leyendo la ventana.
    (En el desinstalador no está nvdaControllerClient.dll: solo va dentro del instalador.) }
  if not ProcesoActivo('nvda.exe') then
  begin
    IniciarVoz;
    DecirConSapi(Msg('BorrarDatos') + ' ' + Msg('TeclasConservar'), True, False);
  end;
  if MsgBox(Msg('BorrarDatos'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    DelTree(Datos, True, True, True);
  DecirConSapi('', True, False);
end;
