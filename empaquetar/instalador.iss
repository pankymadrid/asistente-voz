; Asistente de voz accesible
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
; Pasos, en este orden:
;   1. Bienvenida.
;   2. Solo si no hay lector de pantalla: instalar NVDA, activar el Narrador o
;      seguir sin lector de pantalla.
;   3. Licencia GPL 2 o posterior, con la casilla "Acepto la licencia".
;   4. Permisos, con la casilla "Acepto los permisos".
;   5. Política de privacidad.
;   6. Botón para guardar una copia de la licencia, los permisos y la privacidad.
;   7. Lugar de instalación (por defecto, la carpeta de programas del usuario).
;   8. Accesos directos: escritorio y menú Inicio, y cómo anclar a la barra de tareas.
;   9. Tipo de instalación (versión 0.2.3): liviana (recomendada; el diccionario busca en
;      internet) o completa (diccionario sin internet, que se prepara después desde la
;      configuración). La elección queda en %APPDATA%\AsistenteVoz\instalacion.txt.
;  10. Código de agradecimiento (opcional).
;  11. Instalación.
;  12. Pantalla final: "Hacer un donativo" y "Abrir el asistente ahora".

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
#ifndef NvdaDir
  #define NvdaDir "..\construccion\nvda"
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

function SinAmpersand(Texto: String): String;
begin
  Result := Texto;
  StringChangeEx(Result, '&', '', True);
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

{ Busca una voz en español (el idioma va en hexadecimal: 80A México, C0A España...). }
procedure ElegirVozEspanol;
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
      if (StrToIntDef('$' + Idioma, 0) and $3FF) = $0A then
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
    ElegirVozEspanol;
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
    Ultimo := 'Todavía no he dicho nada.';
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
    Hablar(Texto + ' Aprieta Alt más S para sí, o Alt más N para no.')
  else
    Hablar(Texto + ' Aprieta Enter para seguir.');
  Result := MsgBox(Texto, Tipo, Botones);
end;

{ ------------------------------------------------------- qué decir }

function EstadoCasilla(Marcada: Boolean): String;
begin
  if Marcada then
    Result := 'marcada'
  else
    Result := 'sin marcar';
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
    Result := 'Bienvenida al instalador del Asistente de voz, versión {#AppVersion}. ' +
      'Este instalador habla. Teclas: F5 repite lo último que dije, F6 lee todo el texto de la página, ' +
      'Control me calla y Tab recorre las opciones. Para seguir, aprieta Alt más S, el botón Siguiente. ' +
      'Para salir, aprieta Escape.'
  else if (PaginaSinLector <> nil) and (Pagina = PaginaSinLector.ID) then
    Result := 'Este computador no tiene lector de pantalla funcionando. Un lector de pantalla lee en voz alta ' +
      'todo lo que pasa en Windows. Hay tres opciones; elige con las flechas arriba y abajo. ' +
      'Uno: instalar NVDA, gratuito y libre; es la opción recomendada y ya está elegida. ' +
      'Dos: activar el Narrador de Windows ahora. ' +
      'Tres: seguir sin lector de pantalla; yo te iré leyendo cada paso. ' +
      'Después aprieta Alt más S, Siguiente.'
  else if Pagina = PaginaLicencia.ID then
    Result := 'Licencia. El asistente es software libre, con la licencia GPL 2 o posterior. ' +
      'Para escuchar la licencia completa, aprieta F6; dura varios minutos. ' +
      'Para seguir, marca la casilla Acepto la licencia con Alt más A, y luego aprieta Alt más S.'
  else if Pagina = PaginaPermisos.ID then
    Result := 'Permisos: lo que el asistente puede hacer en tu computador. ' +
      'Para escucharlo completo, aprieta F6. ' +
      'Para seguir, marca la casilla Acepto los permisos con Alt más P, y luego aprieta Alt más S.'
  else if Pagina = PaginaPrivacidad.ID then
    Result := 'Privacidad: qué datos usa el asistente y dónde quedan. No hay que aceptar nada. ' +
      'Para escucharla completa, aprieta F6. Para seguir, Alt más S.'
  else if Pagina = PaginaCopia.ID then
    Result := 'Guardar una copia. Este paso es opcional. El botón Guardar una copia en Documentos, con Alt más G, ' +
      'guarda la licencia, los permisos y la privacidad en Documentos, carpeta Asistente de voz. ' +
      'Para seguir, Alt más S.'
  else if Pagina = wpSelectDir then
    Result := 'Carpeta de instalación: ' + WizardDirValue + '. Aquí no se pide permiso de administrador. ' +
      'Lo normal es dejarla así y apretar Alt más S. Para elegir otra, Alt más E, Examinar.'
  else if Pagina = wpSelectTasks then
  begin
    Tareas := DescribirLista(WizardForm.TasksList);
    Result := 'Accesos directos. Hay dos casillas: ' + Tareas +
      'Con las flechas te mueves y con la barra espaciadora marcas o desmarcas. ' + TEXTO_ANCLAR +
      ' Para seguir, Alt más S.';
  end
  else if (PaginaTipo <> nil) and (Pagina = PaginaTipo.ID) then
  begin
    if OpcionCompleta.Checked then
      Tareas := 'Está elegida la completa.'
    else
      Tareas := 'Está elegida la liviana.';
    Result := 'Tipo de instalación. Hay dos opciones; elige con las flechas arriba y abajo. ' +
      'Uno: liviana, la recomendada. El diccionario, cuando preguntas qué significa una palabra, busca en ' +
      'internet, en Wikcionario. Dos: completa. Además deja preparado un diccionario sin internet, que se ' +
      'descarga después desde la configuración, del orden de 100 megabytes. ' + Tareas +
      ' Para seguir, Alt más S.';
  end
  else if Pagina = PaginaCodigo.ID then
    Result := 'Código de agradecimiento, opcional. Si donaste o pagaste al descargar, escribe tu código ' +
      'o pégalo con Control más V. Si no tienes, déjalo vacío. Para seguir, Alt más S.'
  else if Pagina = wpReady then
    Result := 'Listo para instalar. Para escuchar el resumen, aprieta F6. ' +
      'Para instalar, aprieta Alt más I. Para volver atrás, Alt más A.'
  else if Pagina = wpPreparing then
    Result := 'Preparando la instalación. ' + WizardForm.PreparingLabel.Caption
  else if Pagina = wpInstalling then
    Result := 'Instalando. Espera un momento; te aviso cuando termine.'
  else if Pagina = wpFinished then
    Result := 'Listo: el asistente quedó instalado. La casilla Abrir el asistente ahora está ' +
      EstadoCasilla(WizardForm.RunList.Checked[0]) + '. ' +
      'Para anclarlo a la barra de tareas: abre el menú Inicio, escribe Asistente de voz, aprieta la tecla ' +
      'Aplicaciones y elige Anclar a la barra de tareas. Si quieres apoyar el proyecto, el botón ' +
      'Hacer un donativo está en Alt más D. Para terminar, aprieta Enter, Finalizar.';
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
      Result := SinAmpersand(TNewCheckBox(C).Caption) + ', casilla ' +
        EstadoCasilla(TNewCheckBox(C).Checked) + '. Se marca con la barra espaciadora.';
  end
  else if C is TNewRadioButton then
    Result := SinAmpersand(TNewRadioButton(C).Caption) + ', opción elegida. Las otras, con las flechas.'
  else if C is TNewCheckListBox then
  begin
    Lista := TNewCheckListBox(C);
    if Lista.ItemIndex >= 0 then
      Result := SinAmpersand(Lista.ItemCaption[Lista.ItemIndex]) + ', casilla ' +
        EstadoCasilla(Lista.Checked[Lista.ItemIndex]) + '.';
  end
  else if C is TRichEditViewer then
    Result := 'Texto de la página. Para escucharlo entero, aprieta F6; para callarme, Control.'
  else if C is TNewMemo then
    Result := 'Resumen de la instalación. Para escucharlo, aprieta F6.'
  else if C = WizardForm.DirEdit then
    Result := 'Carpeta de instalación, campo para escribir: ' + WizardForm.DirEdit.Text + '.'
  else if C = PaginaCodigo.Edits[0] then
    Result := 'Código de agradecimiento, campo para escribir. Es opcional: si no tienes, déjalo vacío.'
  else if C is TNewButton then
    Result := SinAmpersand(TNewButton(C).Caption) + ', botón.';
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
  PaginaSinLector := CreateCustomPage(wpWelcome, 'Este computador no tiene lector de pantalla',
    'Un lector de pantalla lee en voz alta todo lo que pasa en Windows.');
  Texto := TNewStaticText.Create(PaginaSinLector);
  Texto.Parent := PaginaSinLector.Surface;
  Texto.Width := PaginaSinLector.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := 'No encontré NVDA, JAWS ni el Narrador funcionando. Elige una opción con las flechas ' +
    'y aprieta Siguiente. NVDA es gratuito y libre (licencia GPL 2 o posterior), de NV Access.';
  Arriba := Texto.Top + Texto.Height + ScaleY(12);
  if NVDA_EXE <> '' then
  begin
    OpcionNvda := NuevaOpcion(PaginaSinLector, '&Instalar NVDA (recomendado, gratuito y libre)', Arriba);
    Arriba := Arriba + ScaleY(26);
  end;
  OpcionNarrador := NuevaOpcion(PaginaSinLector, 'Activar el &Narrador de Windows ahora', Arriba);
  Arriba := Arriba + ScaleY(26);
  OpcionSeguir := NuevaOpcion(PaginaSinLector, 'Seguir sin lector de pan&talla (el instalador te va leyendo)', Arriba);
  if OpcionNvda <> nil then
    OpcionNvda.Checked := True
  else
    OpcionNarrador.Checked := True;
end;

procedure AbrirNvda;
var
  Codigo: Integer;
begin
  DecirConSapi('Voy a abrir NVDA. En unos segundos empezará a hablar con su propia voz, y desde ahí ' +
    'NVDA leerá este instalador. NVDA abrirá su ventana de bienvenida: para dejarlo instalado, elige ' +
    'Instalar NVDA en este computador. Windows pedirá permiso de administrador y esa ventana no se ' +
    'puede leer: aprieta Windows más T, luego Fin, luego Enter y luego Alt más S. ' +
    'Cuando termines con NVDA, vuelve a este instalador con Alt más Tab.', True, True);
  ExtractTemporaryFile(NVDA_EXE);
  if not Exec(ExpandConstant('{tmp}\') + NVDA_EXE, '', '', SW_SHOWNORMAL, ewNoWait, Codigo) then
    Avisar('No pude abrir NVDA. Puedes descargarlo después desde nvaccess.org.', mbError, MB_OK)
  else
    Lector := 'nvda';  { desde ahora se habla por NVDA (si todavía no arranca, se usa la voz de Windows) }
end;

procedure ActivarNarrador;
var
  Codigo: Integer;
begin
  DecirConSapi('Voy a activar el Narrador de Windows. Desde ahora te leerá él. ' +
    'Para apagarlo después, aprieta Control más Windows más Enter.', True, True);
  if Exec(ExpandConstant('{sysnative}\Narrator.exe'), '', '', SW_SHOWNORMAL, ewNoWait, Codigo) then
    Lector := 'narrador'
  else
    Avisar('No pude activar el Narrador. Puedes activarlo con Control más Windows más Enter.', mbError, MB_OK);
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
  Ok := CopyFile(ExpandConstant('{tmp}\licencia.txt'), Carpeta + '\Licencia GPL 2 o posterior.txt', False);
  Ok := CopyFile(ExpandConstant('{tmp}\permisos.txt'), Carpeta + '\Permisos del asistente.txt', False) and Ok;
  Ok := CopyFile(ExpandConstant('{tmp}\privacidad.txt'), Carpeta + '\Politica de privacidad.txt', False) and Ok;
  if Ok then
    Avisar('Guardé la licencia, los permisos y la política de privacidad en Documentos, ' +
      'carpeta "Asistente de voz".', mbInformation, MB_OK)
  else
    Avisar('No pude guardar la copia en ' + Carpeta + '.', mbError, MB_OK);
end;

procedure Donar(Sender: TObject);
var
  Codigo: Integer;
begin
  if URL_DONACIONES = '' then
    Avisar('La página de donaciones todavía no está lista. Gracias por querer ayudar: ' +
      'puedes donar más adelante desde la configuración del asistente.', mbInformation, MB_OK)
  else
    ShellExec('open', URL_DONACIONES, '', '', SW_SHOWNORMAL, ewNoWait, Codigo);
end;

function InitializeSetup: Boolean;
begin
  IniciarVoz;
  DetectarLector;
  if Lector = '' then
    DecirConSapi('Abriendo el instalador del Asistente de voz.', True, False);
  Result := True;
end;

procedure InitializeWizard;
var
  Texto: TNewStaticText;
  Boton: TNewButton;
begin
  CrearPaginaSinLector;
  PaginaLicencia := PaginaConTexto(PaginaSinLector.ID, 'Licencia',
    'El asistente es software libre, con la licencia GPL 2 o posterior. Léela y marca la casilla para seguir.',
    'licencia.rtf', '&Acepto la licencia', AceptoLicencia, VisorLicencia);
  PaginaPermisos := PaginaConTexto(PaginaLicencia.ID, 'Permisos',
    'Lo que el asistente puede hacer en tu computador. Léelo y marca la casilla para seguir.',
    'permisos.rtf', 'Acepto los &permisos', AceptoPermisos, VisorPermisos);
  PaginaPrivacidad := PaginaConTexto(PaginaPermisos.ID, 'Privacidad',
    'Qué datos usa el asistente y dónde quedan. No hay que aceptar nada aquí.',
    'privacidad.rtf', '', SinCasilla, VisorPrivacidad);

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

  PaginaTipo := CreateCustomPage(wpSelectTasks, 'Tipo de instalación',
    'Liviana (recomendada) o completa. Se puede cambiar después en la configuración.');
  Texto := TNewStaticText.Create(PaginaTipo);
  Texto.Parent := PaginaTipo.Surface;
  Texto.Width := PaginaTipo.SurfaceWidth;
  Texto.WordWrap := True;
  Texto.Caption := 'La liviana busca en internet el significado de las palabras (Wikcionario). ' +
    'La completa deja preparado un diccionario sin internet, que se descarga después desde la ' +
    'configuración (botón Diccionario), del orden de 100 MB.';
  OpcionLiviana := NuevaOpcion(PaginaTipo, 'Instalación &liviana (recomendada)', Texto.Top + Texto.Height + ScaleY(12));
  OpcionCompleta := NuevaOpcion(PaginaTipo, 'Instalación co&mpleta (con diccionario sin internet)',
    OpcionLiviana.Top + ScaleY(26));
  OpcionLiviana.Checked := True;

  PaginaCodigo := CreateInputQueryPage(PaginaTipo.ID, 'Código de agradecimiento (opcional)',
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

  { Botón para repetir, abajo a la izquierda (lo mismo que F5). }
  BotonRepetir := TNewButton.Create(WizardForm);
  BotonRepetir.Parent := WizardForm;
  BotonRepetir.Caption := '&Repetir (F5)';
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
  if CurPageID = wpSelectTasks then
    WizardForm.SelectTasksLabel.Caption := 'Elige los accesos directos que quieres. ' + TEXTO_ANCLAR;
  if CurPageID <> wpWelcome then
    DetectarLector;  { pudo empezar NVDA o el Narrador durante la instalación }
  TextoPendiente := TextoDePagina(CurPageID);
  PaginaHora := MilisegundosDesdeInicio;
  PaginaPendiente := TextoPendiente <> '';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = PaginaSinLector.ID then
  begin
    if (OpcionNvda <> nil) and OpcionNvda.Checked then
      AbrirNvda
    else if OpcionNarrador.Checked then
      ActivarNarrador;
  end
  else if (CurPageID = PaginaLicencia.ID) and not AceptoLicencia.Checked then
  begin
    Avisar('Para seguir, marca la casilla "Acepto la licencia" (con Alt más A o la barra espaciadora).',
      mbError, MB_OK);
    Result := False;
  end
  else if (CurPageID = PaginaPermisos.ID) and not AceptoPermisos.Checked then
  begin
    Avisar('Para seguir, marca la casilla "Acepto los permisos" (con Alt más P o la barra espaciadora).',
      mbError, MB_OK);
    Result := False;
  end;
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  Confirm := False;
  Cancel := Avisar('¿Quieres salir de la instalación? El asistente no quedará instalado.',
    mbConfirmation, MB_YESNO) = IDYES;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo, Archivo: String;
  Resultado: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  { Tipo de instalación: el asistente lo lee al iniciar y borra el archivo. }
  Archivo := ExpandConstant('{userappdata}\AsistenteVoz\instalacion.txt');
  ForceDirectories(ExtractFileDir(Archivo));
  if OpcionCompleta.Checked then
    SaveStringToFile(Archivo, 'completa', False)
  else
    SaveStringToFile(Archivo, 'liviana', False);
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
    Avisar('El código de agradecimiento no es válido. El asistente quedó instalado igual; ' +
      'puedes ingresar el código después en la configuración, en "Donaciones y registro voluntario".',
      mbInformation, MB_OK);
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
