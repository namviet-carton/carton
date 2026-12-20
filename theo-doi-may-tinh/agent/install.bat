@echo off
REM Cai agent cho nguoi dung hien tai: chep vao %LOCALAPPDATA% va tu chay khi dang nhap Windows
set DEST=%LOCALAPPDATA%\NamVietTheoDoi
if not exist "%DEST%" mkdir "%DEST%"
taskkill /IM NamVietTheoDoi.exe /F >nul 2>&1
copy /Y "%~dp0NamVietTheoDoi.exe" "%DEST%\" >nul
copy /Y "%~dp0config.json" "%DEST%\" >nul
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v NamVietTheoDoi /t REG_SZ /d "\"%DEST%\NamVietTheoDoi.exe\"" /f >nul
start "" "%DEST%\NamVietTheoDoi.exe"
echo Da cai dat va khoi dong. Thu muc: %DEST%
pause
