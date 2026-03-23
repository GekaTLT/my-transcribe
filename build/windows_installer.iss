; Inno Setup Script для MyTranscribe (Windows)
;
; Сборка из корня проекта:
;   1. pyinstaller build\transcribe.spec --noconfirm --distpath dist --workpath build\tmp
;   2. iscc build\windows_installer.iss
;
; Результат: dist\MyTranscribe_Setup.exe

#define MyAppName "MyTranscribe"
#define MyAppVersion "1.0.0"
#define MyAppExeName "MyTranscribe.exe"

; Корень проекта — на уровень выше от .iss файла
#define ProjectRoot ".."

[Setup]
AppId={{E8A2F3B1-4C5D-6E7F-8A9B-0C1D2E3F4A5B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
; Пути относительно корня проекта
SourceDir={#ProjectRoot}
OutputDir=dist
OutputBaseFilename=MyTranscribe_Setup
SetupIconFile=build\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=lowest
MinVersion=10.0

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Все файлы из dist\MyTranscribe\ (путь от SourceDir = корень проекта)
Source: "dist\MyTranscribe\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
