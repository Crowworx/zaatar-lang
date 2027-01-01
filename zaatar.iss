; Inno Setup script - builds ZaatarLang-Setup.exe (like the Python installer)
#define MyAppName "ZaatarLang"
#define MyAppVersion "3.0.0"
#define MyAppPublisher "Crowworx"

[Setup]
AppId={{7A617461-6172-4C61-6E67-5A617461724C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ZaatarLang
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist-installer
OutputBaseFilename=ZaatarLang-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesEnvironment=yes

[Tasks]
Name: "addtopath"; Description: "Add ZaatarLang to PATH (recommended)"; GroupDescription: "Options:"
Name: "associate"; Description: "Associate .zt files with ZaatarLang"; GroupDescription: "Options:"

[Files]
Source: "..\dist\zaatar.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\examples\*"; DestDir: "{app}\examples"; Flags: ignoreversion recursesubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\ZaatarLang"; Filename: "cmd.exe"; Parameters: "/k ""{app}\zaatar.exe"" repl"; WorkingDir: "{app}"

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addtopath; Check: NeedsAddPath('{app}')
Root: HKCU; Subkey: "Software\Classes\.zt"; ValueType: string; ValueName: ""; ValueData: "ZaatarLang.File"; Flags: uninsdeletevalue; Tasks: associate
Root: HKCU; Subkey: "Software\Classes\ZaatarLang.File"; ValueType: string; ValueName: ""; ValueData: "ZaatarLang Source File"; Flags: uninsdeletekey; Tasks: associate
Root: HKCU; Subkey: "Software\Classes\ZaatarLang.File\shell\open\command"; ValueType: string; ValueName: ""; ValueData: "cmd /c """"{app}\zaatar.exe"" ""%1"" & pause"""; Tasks: associate

[Run]
Filename: "cmd.exe"; Parameters: "/k ""{app}\zaatar.exe"" --version"; Description: "Verify installation"; Flags: postinstall nowait skipifsilent

[Code]
function NeedsAddPath(Param: string): boolean;
var
  OrigPath: string;
begin
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OrigPath) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + UpperCase(Param) + ';', ';' + UpperCase(OrigPath) + ';') = 0;
end;
