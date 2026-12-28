; Windows kurulum dosyası (Inno Setup 6). Yönetici izni istemez, yalnız bu kullanıcıya kurar.
;   python deploy\paket\topla.py
;   iscc /DSurum=0.5.0 deploy\paket\cirak.iss      → deploy\paket\build\Cirak-0.5.0-Kurulum.exe
#ifndef Surum
  #define Surum "0.0.0"
#endif
#define Python "{app}\python\pythonw.exe"
#define Komut "-B -m cirak.baslat --pencere"

[Setup]
AppId={{8B0D6C0B-5C5E-4C0E-9A53-3B0C1B7C1A54}
AppName=Çırak
AppVersion={#Surum}
AppPublisher=Zamanda Bir Mühendis
AppPublisherURL=https://github.com/zamandabirmuhendis/cirak
DefaultDirName={localappdata}\Programs\Cirak
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\..\LICENSE
SetupIconFile=cirak.ico
UninstallDisplayIcon={app}\cirak.ico
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=build
OutputBaseFilename=Cirak-{#Surum}-Kurulum

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: masaustu; Description: "Masaüstüne simge koy"
Name: acilista; Description: "Bilgisayar açılınca Çırak da açılsın"; Flags: unchecked

[InstallDelete]
; güncellemede eski sürümden kalan dosya olmasın. Kişisel veriler burada değil, %LOCALAPPDATA%\Çırak içindedir
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\server"
Type: filesandordirs; Name: "{app}\clients"

[Files]
Source: "build\cirak\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "cirak.ico"; DestDir: "{app}"

[Icons]
Name: "{autoprograms}\Çırak"; Filename: "{#Python}"; Parameters: "{#Komut}"; WorkingDir: "{app}\server"; IconFilename: "{app}\cirak.ico"
Name: "{autodesktop}\Çırak"; Filename: "{#Python}"; Parameters: "{#Komut}"; WorkingDir: "{app}\server"; IconFilename: "{app}\cirak.ico"; Tasks: masaustu
Name: "{userstartup}\Çırak"; Filename: "{#Python}"; Parameters: "-B -m cirak.baslat --tarayici-yok"; WorkingDir: "{app}\server"; IconFilename: "{app}\cirak.ico"; Tasks: acilista

[Run]
Filename: "{#Python}"; Parameters: "{#Komut}"; WorkingDir: "{app}\server"; Description: "Çırak'ı aç"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{#Python}"; Parameters: "-B -m cirak.baslat --kapat"; WorkingDir: "{app}\server"; RunOnceId: "kapat"; Flags: waituntilterminated

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
// Güncellemeden önce açık Çırak'ı kapatır; yoksa Windows kullanılan dosyaları değiştirtmez
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Kod: Integer;
begin
  if FileExists(ExpandConstant('{app}\python\pythonw.exe')) then
    Exec(ExpandConstant('{app}\python\pythonw.exe'), '-B -m cirak.baslat --kapat', ExpandConstant('{app}\server'), SW_HIDE, ewWaitUntilTerminated, Kod);
  Result := '';
end;
