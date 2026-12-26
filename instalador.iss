; Compilado pelo empacotar.py, que informa a VERSAO e a pasta do PROGRAMA.
#define NOME "Clicker-Bot"
#define CHAVE "{3C2B6E1A-7C0F-4B57-9D0E-5A1F0C11CB07}"

[Setup]
AppId={{#CHAVE}
AppName={#NOME}
AppVersion={#VERSAO}
AppPublisher={#NOME}
DefaultDirName={autopf}\{#NOME}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
SetupIconFile=clicker_bot\icone.ico
UninstallDisplayIcon={app}\{#NOME}.exe
WizardStyle=modern
OutputDir=dist
OutputBaseFilename={#NOME}-{#VERSAO}

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[InstallDelete]
; arquivos que a versão nova não tem mais
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#PROGRAMA}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#NOME}"; Filename: "{app}\{#NOME}.exe"

[Registry]
; Só na primeira instalação: atualizar não religa o que o usuário desligou no menu do ícone.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#NOME}"; ValueData: """{app}\{#NOME}.exe"" --escondido"; Check: PrimeiraVez

[Run]
Filename: "{app}\{#NOME}.exe"; Description: "{cm:LaunchProgram,{#NOME}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#NOME}.exe"; Flags: nowait; Check: WizardSilent

[UninstallDelete]
; o motor e os modelos baixados pelo app (gigabytes); uma versão nova instalada por cima os mantém
Type: filesandordirs; Name: "{localappdata}\{#NOME}\modelos"

[UninstallRun]
; pedir para fechar só esconderia a janela
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im {#NOME}.exe"; Flags: runhidden; RunOnceId: "Fechar"

[Code]
var
  JaInstalado: Boolean;

function InitializeSetup: Boolean;
begin
  JaInstalado := RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#CHAVE}_is1');
  Result := True;
end;

function PrimeiraVez: Boolean;
begin
  Result := not JaInstalado;
end;

procedure CurUninstallStepChanged(Passo: TUninstallStep);
begin
  // também quando foi religado pelo menu do ícone
  if Passo = usUninstall then
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', '{#NOME}');
end;
