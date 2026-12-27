; StreetGraph Windows x64 1-Click Per-User Automatic Installer (Inno Setup 6/7)
; Built via: pwsh -File tools\build-windows-installer.ps1
;
; Double-clicking StreetGraph-Setup.exe installs automatically into
; %LOCALAPPDATA%\Programs\StreetGraph (zero admin UAC prompts, zero Next clicks),
; creates Start Menu & Desktop icons, and launches StreetGraph immediately.

#ifndef MyAppVersion
  #define MyAppVersion "1.4.1"
#endif
#ifndef MyAppBuild
  #define MyAppBuild "60"
#endif
#define MyAppName "StreetGraph"
#define MyAppPublisher "Consilio Operazioni Inc."
#define MyAppExeName "StreetGraph.exe"

[Setup]
AppId={{9C4D2A73-6E18-4F92-8B35-A1D47C90E521}
AppName={#MyAppName}
AppVersion={#MyAppVersion} (Build {#MyAppBuild})
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL=https://github.com/leandrop0x/streetgraph
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
; Streamlined automatic install: double-click -> installs -> launches StreetGraph
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
DisableFinishedPage=yes
; Per-user install: never requires IT Administrator privileges
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=StreetGraph-Setup-{#MyAppVersion}-{#MyAppBuild}-x64
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName} {#MyAppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
; Full Flutter Windows release bundle (StreetGraph.exe, ss_ffi.dll, plugins, data\)
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; App-local Microsoft Visual C++ x64 CRT DLLs so fresh PCs need no VC++ Redistributable install
#ifdef CrtDir
Source: "{#CrtDir}\vcruntime140.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#CrtDir}\vcruntime140_1.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#CrtDir}\msvcp140.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#CrtDir}\msvcp140_1.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#CrtDir}\msvcp140_2.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#CrtDir}\concrt140.dll"; DestDir: "{app}"; Flags: ignoreversion
#endif

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait skipifsilent
