; Aufruf über tools/installer/build.py, das AppVersion, SourceDir und OutputDir setzt

[Setup]
AppId={{B6E0D1C4-2F1B-4E7A-9C55-3A8D7E2F4B90}
AppName=finn-gewinnt
AppVersion={#AppVersion}
AppPublisher=Christian Baumann
DefaultDirName={localappdata}\Programs\finn-gewinnt
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=finn-gewinnt-setup
SetupIconFile=finn-gewinnt.ico
UninstallDisplayIcon={app}\finn-gewinnt.ico
WizardStyle=modern
; Ein Update beendet die laufende App, ihre Konsole wird nicht neu gestartet
CloseApplications=force
CloseApplicationsFilter=*.exe,*.dll,*.pyd
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

; Reste der alten Version entfernen; der Datenordner liegt außerhalb
[InstallDelete]
Type: filesandordirs; Name: "{app}\Lib"
Type: files; Name: "{app}\*.dll"
Type: files; Name: "{app}\*.pyd"
Type: files; Name: "{app}\*.zip"
Type: files; Name: "{app}\*._pth"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\finn-gewinnt"; Filename: "{app}\python.exe"; Parameters: "-I -m finn_gewinnt.desktop"; IconFilename: "{app}\finn-gewinnt.ico"
Name: "{autodesktop}\finn-gewinnt"; Filename: "{app}\python.exe"; Parameters: "-I -m finn_gewinnt.desktop"; IconFilename: "{app}\finn-gewinnt.ico"

; Zur Laufzeit entstandene __pycache__-Ordner
[UninstallDelete]
Type: filesandordirs; Name: "{app}\Lib"
