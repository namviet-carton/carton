@echo off
REM Bien dich bo cai. Can cai Inno Setup 6 truoc: https://jrsoftware.org/isdl.php
cd /d "%~dp0"
if not exist "..\dist\NamVietTheoDoi.exe" (
  echo [LOI] Chua co ..\dist\NamVietTheoDoi.exe - hay chay agent\build.bat truoc.
  pause & exit /b 1
)
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% ( echo [LOI] Chua cai Inno Setup 6. & pause & exit /b 1 )
%ISCC% NamVietTheoDoi.iss
echo.
echo Xong. Bo cai nam o: installer\Output\CaiDat_TheoDoiMayTinh.exe
pause
