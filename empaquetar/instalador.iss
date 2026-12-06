; Asistente de voz accesible
; Copyright (C) 2026 Punky y colaboradores
; Licencia: GPL 2 o posterior. Ver el archivo COPYING. Sin ninguna garantía.
;
; Instalador para Windows, hecho con Inno Setup (ver instalador-y-primer-inicio.md).
; No compilar directo: lo compila empaquetar\construir_windows.py, que le pasa
; la versión, la dirección de donaciones (de proyecto.ini) y las carpetas.
;
; Pasos, en este orden:
;   1. Bienvenida.
;   2. Licencia GPL 2 o posterior, con la casilla "Acepto la licencia".
;   3. Permisos, con la casilla "Acepto los permisos".
;   4. Política de privacidad.
;   5. Botón para guardar una copia de la licencia, los permisos y la privacidad.
;   6. Lugar de instalación (por defecto, la carpeta de programas del usuario).
;   7. Accesos directos: escritorio y menú Inicio, y cómo anclar a la barra de tareas.
;   8. Código de agradecimiento (opcional).
;   9. Instalación.
;  10. Pantalla final: "Hacer un donativo" y "Abrir el asistente ahora".

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef UrlDonaciones
  #define UrlDonaciones ""
#endif
#ifndef Fuente
  #define Fuente "..\construccion\dist\AsistenteVoz"
#endif
#ifndef Textos
  #define Textos "..\construccion\textos"
#endif
#ifndef Salida
  #define Salida "..\dist"
#endif

[Setup]
AppId={{B8E2C9A4-5D0F-4A7E-9C1B-3F6A2D8E7C10}
AppName=Asistente de voz
AppVersion={#AppVersion}
AppVerName=Asistente de voz {#AppVersion}
AppPublisher=Proyecto Asistente de voz
AppCopyright=Copyright (C) 2026 Punky y colaboradores. GPL 2 o posterior.
; Por defecto en la carpeta de programas del usuario: no pide permiso de administrador.
PrivilegesRequired=lowest
DefaultDirName={autopf}\Asistente de voz
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes
DisableReadyPage=no
WizardStyle=modern
ShowLanguageDialog=no
OutputDir={#Salida}
OutputBaseFilename=AsistenteVoz-{#AppVersion}-instalador
SetupIconFile=asistente.ico
UninstallDisplayIcon={app}\AsistenteVoz.exe
UninstallDisplayName=Asistente de voz
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Si el asistente está abierto, el instalador y el desinstalador lo avisan.
AppMutex=Local\AsistenteVozAccesible
CloseApplications=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un ícono en el &escritorio"
Name: "menuinicio"; Description: "Crear un ícono en el menú &Inicio"

[Files]
Source: "{#Fuente}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; Textos que se muestran durante la instalación (no se instalan: ya van en {app}).
Source: "{#Textos}\*"; Flags: dontcopy

[Icons]
Name: "{autodesktop}\Asistente de voz"; Filename: "{app}\AsistenteVoz.exe"; Tasks: escritorio
Name: "{autoprograms}\Asistente de voz"; Filename: "{app}\AsistenteVoz.exe"; Tasks: menuinicio

[Run]
Filename: "{app}\AsistenteVoz.exe"; Description: "Abrir el asistente ahora"; Flags: postinstall nowait skipifsilent

[Messages]
es.FinishedLabel=El asistente quedó instalado.%n%nPara anclarlo a la barra de tareas (Windows no deja que los programas lo hagan solos): abre el menú Inicio, escribe Asistente de voz, aprieta la tecla Aplicaciones y elige "Anclar a la barra de tareas".%n%nEl asistente es gratuito y libre. Si quieres apoyarlo, usa el botón "Hacer un donativo".

[Code]
const
  TEXTO_ANCLAR = 'Windows 10 no deja que los programas se anclen solos a la barra de tareas. ' +
    'Para anclarlo a mano: abre el menú Inicio, escribe Asistente de voz, aprieta la tecla ' +
    'Aplicaciones y elige "Anclar a la barra de tareas".';
  URL_DONACIONES = '{#UrlDonaciones}';

var
  PaginaLicencia, PaginaPermisos, PaginaPrivacidad, PaginaCopia: TWizardPage;
  AceptoLicencia, AceptoPermisos: TNewCheckBox;
  PaginaCodigo: TInputQueryWizardPage;
  BotonDonar: TNewButton;

function CargarTexto(Nombre: String): AnsiString;
var
  Texto: AnsiString;
begin
  ExtractTemporaryFile(Nombre);
  if not LoadStringFromFile(ExpandConstant('{tmp}\') + Nombre, Texto) then
    Texto := '';
  Result := Texto;
end;

{ Página con un texto largo (RTF, se lee con NVDA) y, si se pide, una casilla. }
function PaginaConTexto(Despues: Integer; Titulo, Descripcion, ArchivoRtf, TextoCasilla: String;
  var Casilla: TNewCheckBox): TWizardPage;
var
  Pagina: TWizardPage;
  Visor: TRichEditViewer;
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

procedure GuardarCopia(Sender: TObject);
var
  Carpeta: String;
  Ok: Boolean;
begin
  Carpeta := ExpandConstant('{userdocs}\Asistente de voz');
  ForceDirectories(Carpeta);
  ExtractTemporaryFile('licencia.txt');
  ExtractTemporaryFile('permisos.txt');
  ExtractTemporaryFile('privacidad.txt');
  Ok := FileCopy(ExpandConstant('{tmp}\licencia.txt'), Carpeta + '\Licencia GPL 2 o posterior.txt', False);
  Ok := FileCopy(ExpandConstant('{tmp}\permisos.txt'), Carpeta + '\Permisos del asistente.txt', False) and Ok;
  Ok := FileCopy(ExpandConstant('{tmp}\privacidad.txt'), Carpeta + '\Politica de privacidad.txt', False) and Ok;
  if Ok then
    MsgBox('Guardé la licencia, los permisos y la política de privacidad en Documentos, ' +
      'carpeta "Asistente de voz".', mbInformation, MB_OK)
  else
    MsgBox('No pude guardar la copia en ' + Carpeta + '.', mbError, MB_OK);
end;

procedure Donar(Sender: TObject);
var
  Codigo: Integer;
begin
  if URL_DONACIONES = '' then
    MsgBox('La página de donaciones todavía no está lista. Gracias por querer ayudar: ' +
      'puedes donar más adelante desde la configuración del asistente.', mbInformation, MB_OK)
  else
    ShellExec('open', URL_DONACIONES, '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
end;

procedure InitializeWizard;
var
  Texto: TNewStaticText;
  Boton: TNewButton;
begin
  PaginaLicencia := PaginaConTexto(wpWelcome, 'Licencia',
    'El asistente es software libre, con la licencia GPL 2 o posterior. Léela y marca la casilla para seguir.',
    'licencia.rtf', '&Acepto la licencia', AceptoLicencia);
  PaginaPermisos := PaginaConTexto(PaginaLicencia.ID, 'Permisos',
    'Lo que el asistente puede hacer en tu computador. Léelo y marca la casilla para seguir.',
    'permisos.rtf', 'Acepto los &permisos', AceptoPermisos);
  PaginaPrivacidad := PaginaConTexto(PaginaPermisos.ID, 'Privacidad',
    'Qué datos usa el asistente y dónde quedan. No hay que aceptar nada aquí.',
    'privacidad.rtf', '', AceptoPermisos);

  PaginaCopia := CreateCustomPage(PaginaPrivacidad.ID, 'Guardar una copia',
    'Puedes guardar una copia de la licencia, los permisos y la privacidad. Este paso es opcional.');
  Texto := TNewStaticText.Create(PaginaCopia);
  Texto.Parent := PaginaCopia.Surface;
  Texto.Width := PaginaCopia.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := 'El botón guarda los tres textos en Documentos, carpeta "Asistente de voz". ' +
    'Además, quedan instalados en la carpeta del programa.';
  Boton := TNewButton.Create(PaginaCopia);
  Boton.Parent := PaginaCopia.Surface;
  Boton.Top := Texto.Top + Texto.Height + ScaleY(12);
  Boton.Width := ScaleX(300);
  Boton.Height := ScaleY(26);
  Boton.Caption := '&Guardar una copia en Documentos';
  Boton.OnClick := @GuardarCopia;

  PaginaCodigo := CreateInputQueryPage(wpSelectTasks, 'Código de agradecimiento (opcional)',
    'Si donaste o pagaste al descargar, escribe o pega tu código y no te volveremos a pedir donaciones.',
    'Si no tienes código, deja el campo vacío y aprieta Siguiente. Se revisa sin internet. ' +
    'También puedes ingresarlo después en la configuración del asistente.');
  PaginaCodigo.Add('&Código de agradecimiento:', False);

  BotonDonar := TNewButton.Create(WizardForm);
  BotonDonar.Parent := WizardForm.FinishedPage;
  BotonDonar.Caption := 'Hacer un &donativo';
  BotonDonar.Width := ScaleX(200);
  BotonDonar.Height := ScaleY(26);
  BotonDonar.Left := WizardForm.FinishedLabel.Left;
  BotonDonar.Top := WizardForm.FinishedPage.Height - BotonDonar.Height - ScaleY(12);
  BotonDonar.OnClick := @Donar;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpSelectTasks then
    WizardForm.SelectTasksLabel.Caption := 'Elige los accesos directos que quieres. ' + TEXTO_ANCLAR;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = PaginaLicencia.ID) and not AceptoLicencia.Checked then
  begin
    MsgBox('Para seguir, marca la casilla "Acepto la licencia" (con la barra espaciadora).',
      mbError, MB_OK);
    Result := False;
  end
  else if (CurPageID = PaginaPermisos.ID) and not AceptoPermisos.Checked then
  begin
    MsgBox('Para seguir, marca la casilla "Acepto los permisos" (con la barra espaciadora).',
      mbError, MB_OK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo, Archivo: String;
  Resultado: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  Codigo := Trim(PaginaCodigo.Values[0]);
  if Codigo = '' then
    exit;
  { El mismo programa revisa la firma del código, sin internet. }
  if Exec(ExpandConstant('{app}\AsistenteVoz.exe'), '--verificar-codigo "' + Codigo + '"', '',
          SW_HIDE, ewWaitUntilTerminated, Resultado) and (Resultado = 0) then
  begin
    Archivo := ExpandConstant('{userappdata}\AsistenteVoz\codigo-instalador.txt');
    ForceDirectories(ExtractFileDir(Archivo));
    SaveStringToFile(Archivo, Codigo, False);
  end
  else
    MsgBox('El código de agradecimiento no es válido. El asistente quedó instalado igual; ' +
      'puedes ingresar el código después en la configuración, en "Donaciones y registro voluntario".',
      mbInformation, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Datos: String;
begin
  if CurUninstallStep <> usPostUninstall then
    exit;
  { El inicio automático del asistente apunta al programa que se acaba de borrar. }
  RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run',
    'AsistenteVozAccesible');
  Datos := ExpandConstant('{userappdata}\AsistenteVoz');
  if DirExists(Datos) then
    if MsgBox('¿Quieres borrar también tus datos personales guardados? Son la configuración, ' +
              'tu nombre y el registro de donante, si los diste. Si eliges No, quedan guardados ' +
              'por si vuelves a instalar el asistente.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Datos, True, True, True);
end;
