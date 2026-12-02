#define MyAppName "Silika Plant Manager"
#define MyAppVersion "1.0.0"
#define MyAppExeName "SilikaPlantManager.exe"

[Setup]
AppId={{8A74C1E2-3B69-4D51-9A7C-5F2E8B1D6403}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Silika Plant Manager
DefaultDirName={autopf}\SilikaPlantManager
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=SilikaPlantManager-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes
CloseApplicationsFilter={#MyAppExeName}
SetupLogging=yes

[Tasks]
Name: "desktopicon"; Description: "Buat shortcut di Desktop"; GroupDescription: "Shortcut tambahan:"

[Files]
Source: "build\staging\SilikaPlantManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan Silika Plant Manager"; Flags: nowait postinstall skipifsilent
