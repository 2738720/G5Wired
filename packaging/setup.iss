[Setup]
AppId=G5Wired
AppName=G5Wired
AppVersion=1.0.1
VersionInfoVersion=1.0.1.0
AppPublisher=Ovi
AppPublisherURL=https://github.com/2738720/G5Wired
DefaultDirName={localappdata}\Programs\G5Wired
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\G5Wired.exe
SetupIconFile=..\build\G5Wired.ico
OutputDir=..\dist
OutputBaseFilename=G5Wired-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\G5Wired\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "installed.flag"; DestDir: "{app}"

[Icons]
Name: "{autoprograms}\G5Wired"; Filename: "{app}\G5Wired.exe"
Name: "{autodesktop}\G5Wired"; Filename: "{app}\G5Wired.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\G5Wired.exe"; Description: "Launch G5Wired"; Flags: nowait postinstall skipifsilent
