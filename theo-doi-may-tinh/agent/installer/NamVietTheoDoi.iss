; ============================================================================
;  Bo cai dat phan mem theo doi hoat dong may tinh - Nam Viet
;  Bien dich bang Inno Setup (mien phi): https://jrsoftware.org/isdl.php
;  Xem build_installer.bat de bien dich tu dong.
; ============================================================================

#define AppName "Nam Viet - Theo doi may tinh"
#define AppVersion "1.0"
#define AppPublisher "Cong ty Nam Viet"
#define ExeName "NamVietTheoDoi.exe"

[Setup]
AppId={{B5435327-A61A-4BED-AD6D-BABD1DD4B38F}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\NamVietTheoDoi
DefaultGroupName=Nam Viet
DisableProgramGroupPage=yes
; Can quyen Administrator de cai cho moi nguoi dung va tu chay khi dang nhap
PrivilegesRequired=admin
OutputDir=Output
OutputBaseFilename=CaiDat_TheoDoiMayTinh
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Trang thong bao giam sat - nguoi cai phai doc truoc khi tiep tuc
InfoBeforeFile=consent.txt
; Cho phep cai im lang de trien khai hang loat:  CaiDat_TheoDoiMayTinh.exe /VERYSILENT /SERVER=http://192.168.1.10:8765 /TOKEN=ma-bi-mat
AllowCancelDuringInstall=yes

[Languages]
Name: "vi"; MessagesFile: "compiler:Default.isl"

[Files]
; File .exe duoc build.bat tao ra truoc trong thu muc ..\dist
Source: "..\dist\{#ExeName}"; DestDir: "{app}"; Flags: ignoreversion
; config.json se duoc tao lai o buoc sau tu thong tin nguoi dung nhap

[Registry]
; Tu chay khi bat ca nhan vien dang nhap Windows
Root: HKLM; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; \
  ValueType: string; ValueName: "NamVietTheoDoi"; \
  ValueData: """{app}\{#ExeName}"""; Flags: uninsdeletevalue

[Run]
; Chay ngay sau khi cai xong (an). config.json da duoc ghi o buoc ssPostInstall truoc do.
Filename: "{app}\{#ExeName}"; Flags: nowait runhidden

[UninstallRun]
; Tat phan mem truoc khi go
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#ExeName} /F"; \
  Flags: runhidden; RunOnceId: "StopAgent"

[UninstallDelete]
Type: files; Name: "{app}\config.json"

[Code]
var
  CfgPage: TInputQueryWizardPage;

function GetParam(const Name: String): String;
var
  I: Integer; P, S: String;
begin
  Result := '';
  for I := 1 to ParamCount do
  begin
    S := ParamStr(I);
    P := '/' + Name + '=';
    if Pos(Uppercase(P), Uppercase(S)) = 1 then
      Result := Copy(S, Length(P) + 1, MaxInt);
  end;
end;

procedure InitializeWizard;
begin
  CfgPage := CreateInputQueryPage(wpSelectDir,
    'Cau hinh ket noi may chu',
    'Nhap dia chi may chu va ma bi mat (giong trong server_config.json)',
    'Phan mem tren may nhan vien se gui du lieu ve dia chi nay.');
  CfgPage.Add('Dia chi may chu (vi du http://192.168.1.10:8765):', False);
  CfgPage.Add('Ma bi mat (token):', False);
  CfgPage.Values[0] := 'http://192.168.1.10:8765';
  CfgPage.Values[1] := 'doi-ma-bi-mat-nay';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = CfgPage.ID then
  begin
    if Trim(CfgPage.Values[0]) = '' then
    begin
      MsgBox('Vui long nhap dia chi may chu.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

procedure WriteConfig;
var
  Server, Token, Json: String;
begin
  Server := Trim(CfgPage.Values[0]);
  Token := Trim(CfgPage.Values[1]);
  // Cho phep ghi de bang tham so dong lenh khi cai im lang
  if GetParam('SERVER') <> '' then Server := GetParam('SERVER');
  if GetParam('TOKEN') <> '' then Token := GetParam('TOKEN');
  if Server = '' then Server := 'http://192.168.1.10:8765';
  if Token = '' then Token := 'doi-ma-bi-mat-nay';

  Json :=
    '{' + #13#10 +
    '  "server_url": "' + Server + '",' + #13#10 +
    '  "token": "' + Token + '",' + #13#10 +
    '  "sample_seconds": 5,' + #13#10 +
    '  "send_seconds": 60,' + #13#10 +
    '  "idle_seconds": 300,' + #13#10 +
    '  "read_browser_url": true,' + #13#10 +
    '  "poll_seconds": 10' + #13#10 +
    '}' + #13#10;

  SaveStringToFile(ExpandConstant('{app}\config.json'), Json, False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    WriteConfig;
end;
