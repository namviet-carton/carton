@echo off
taskkill /IM NamVietTheoDoi.exe /F >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v NamVietTheoDoi /f >nul 2>&1
rmdir /S /Q "%LOCALAPPDATA%\NamVietTheoDoi"
echo Da go cai dat.
pause
