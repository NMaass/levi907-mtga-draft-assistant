[Setup]
AppName=Levi907's MTGA Draft Assistant
AppVersion=0.1.1
DefaultDirName={localappdata}\Levi907
PrivilegesRequired=lowest
OutputDir=.
OutputBaseFilename=Levi907-Setup
Compression=lzma2/fast
SolidCompression=yes
ArchitecturesAllowed=x64compatible
CloseApplications=yes
UninstallDisplayIcon={app}\Levi907.exe
[Files]
Source: "dist\Levi907\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\Levi907's MTGA Draft Assistant"; Filename: "{app}\Levi907.exe"
[Run]
Filename: "{app}\Levi907.exe"; Description: "Start in the system tray"; Flags: postinstall nowait skipifsilent
