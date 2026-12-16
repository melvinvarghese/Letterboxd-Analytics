#define AppName "Letterboxd Analytics"
#define AppVersion "1.1.0"
#define AppPublisher "Melvin Varghese"
#define AppExeName "LetterboxdAnalytics.exe"

[Setup]
AppId={{2C8D08A8-0E7B-4F20-B2F7-5E8CFD4F3CB1}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/melvinvarghese/Letterboxd-Analytics
AppSupportURL=https://github.com/melvinvarghese/Letterboxd-Analytics/issues
DefaultDirName={localappdata}\Programs\Letterboxd Analytics
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
SetupIconFile=..\assets\app-icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
OutputDir=..\dist
OutputBaseFilename=LetterboxdAnalytics-Setup-{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.1.0.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=Letterboxd Analytics Setup
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}
UninstallDisplayName={#AppName}

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\LetterboxdAnalytics\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\build\MicrosoftEdgeWebView2Setup.exe"; Flags: dontcopy

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch Letterboxd Analytics"; Flags: postinstall nowait skipifsilent

[Code]
const
  WebView2ClientId = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function RuntimeAt(RootKey: Integer; Subkey: String): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(RootKey, Subkey, 'pv', Version);
  Result := Result and (Version <> '') and (Version <> '0.0.0.0');
end;

function IsWebView2RuntimeInstalled: Boolean;
var
  MachineKey: String;
begin
  Result := RuntimeAt(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\' + WebView2ClientId);
  if Result then
    Exit;

  if IsWin64 then
    MachineKey := 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\' + WebView2ClientId
  else
    MachineKey := 'SOFTWARE\Microsoft\EdgeUpdate\Clients\' + WebView2ClientId;

  Result := RuntimeAt(HKLM, MachineKey);
end;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  if IsWebView2RuntimeInstalled then Exit;
  ExtractTemporaryFile('MicrosoftEdgeWebView2Setup.exe');
  if not Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebView2Setup.exe'), '/silent /install', '',
              SW_HIDE, ewWaitUntilTerminated, Code) or not IsWebView2RuntimeInstalled then
    Result := 'Microsoft Edge WebView2 is required. Check your internet connection and retry, or install the Evergreen Runtime from https://developer.microsoft.com/microsoft-edge/webview2/ then retry setup.';
end;
