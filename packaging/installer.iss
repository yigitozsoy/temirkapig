; temir kapıg — Inno Setup 6 kurulum betiği (tamga ailesi)
; Doğrudan değil, packaging\build.ps1 üzerinden derleyin (önce PyInstaller çıktısı gerekir).
; Yönetici izni istemez: varsayılan olarak %LOCALAPPDATA%\Programs\temirkapig klasörüne kurulur.
; Kullanıcı verileri (%LOCALAPPDATA%\temirkapig: tercihler, son girdiler) kaldırmada SİLİNMEZ.

#include "version.iss"
#define AppName "temir kapıg"
#define AppDir "temirkapig"
#define AppExe "temirkapig.exe"
#define AppUserModelID "tamga.temirkapig"

[Setup]
; AppId DEĞİŞTİRME (CLAUDE.md)
AppId={{EA819D24-4297-4D6D-989A-E1E762DD083A}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=tamga
DefaultDirName={autopf}\{#AppDir}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\build\installer
OutputBaseFilename=temirkapig-setup-{#AppVersion}
SetupIconFile=..\temirkapig\assets\logo.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
LicenseFile=..\LICENSE
VersionInfoDescription={#AppName} kurulumu
VersionInfoProductName={#AppName}
VersionInfoVersion={#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
ChangesAssociations=yes
WizardStyle=modern
CloseApplications=no
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
turkish.Desc=Makine mühendisliği hesapları
english.Desc=Mechanical engineering calculations
turkish.LaunchApp=temir kapıg'ı aç
english.LaunchApp=Open temir kapıg

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\build\dist\temirkapig\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; güncellemede eski sürümden kalan Python / Qt dosyaları karışmasın
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "{cm:Desc}"; AppUserModelID: "{#AppUserModelID}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "{cm:Desc}"; AppUserModelID: "{#AppUserModelID}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\App Paths\{#AppExe}"; ValueType: string; ValueData: "{app}\{#AppExe}"; Flags: uninsdeletekey
; .tmrkpg proje dosyası: çift tıkla temir kapıg'da açılır
Root: HKA; Subkey: "Software\Classes\.tmrkpg"; ValueType: string; ValueData: "temirkapig.proje"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.tmrkpg\OpenWithProgids"; ValueType: string; ValueName: "temirkapig.proje"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\temirkapig.proje"; ValueType: string; ValueData: "temir kapıg projesi"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\temirkapig.proje\DefaultIcon"; ValueType: string; ValueData: "{app}\{#AppExe},0"
Root: HKA; Subkey: "Software\Classes\temirkapig.proje\shell\open\command"; ValueType: string; ValueData: """{app}\{#AppExe}"" ""%1"""

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[Code]
// Çalışan temir kapıg'ı kapat (dosyalar kilitli kalmasın); tercihler her değişiklikte yazıldığı için veri kaybı olmaz.
procedure QuitRunning();
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM {#AppExe} /F', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  QuitRunning();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    QuitRunning();
end;
