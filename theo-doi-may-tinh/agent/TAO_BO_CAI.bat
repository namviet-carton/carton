@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"
title Tao bo cai - Nam Viet Theo doi may tinh

echo ============================================================
echo   TAO FILE CAI DAT (chi lam 1 lan, tren may Windows nay)
echo ============================================================
echo.
echo File tao ra se la MOT file duy nhat: CaiDat_TheoDoiMayTinh.exe
echo Copy file do sang may nhan vien, bam dup la tu cai het.
echo.

REM ---------- 1. Nhap dia chi may chu va ma bi mat ----------
set "SERVER=http://192.168.1.10:8765"
set "TOKEN=doi-ma-bi-mat-nay"
set /p "SERVER=Dia chi may chu [%SERVER%]: "
set /p "TOKEN=Ma bi mat (giong server_config.json) [%TOKEN%]: "

> config.json echo {
>> config.json echo   "server_url": "%SERVER%",
>> config.json echo   "token": "%TOKEN%",
>> config.json echo   "sample_seconds": 5,
>> config.json echo   "send_seconds": 60,
>> config.json echo   "idle_seconds": 300,
>> config.json echo   "read_browser_url": true,
>> config.json echo   "poll_seconds": 10
>> config.json echo }
echo.
echo Da ghi config.json (may chu = %SERVER%)
echo.

REM ---------- 2. Tim Python, neu chua co thi cai bang winget ----------
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY ( python --version >nul 2>&1 && set "PY=python" )

if not defined PY (
  echo Chua co Python. Dang cai Python tu dong bang winget...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
  REM Thu tim lai Python sau khi cai
  py -3 --version >nul 2>&1 && set "PY=py -3"
  if not defined PY (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
  )
)

if not defined PY (
  echo.
  echo [!] Khong tim thay Python sau khi cai.
  echo     Vui long DONG cua so nay, mo lai TAO_BO_CAI.bat lan nua.
  echo     Neu van loi: cai Python tay tai https://www.python.org/downloads/
  echo     ^(nho tick "Add Python to PATH"^) roi chay lai file nay.
  echo.
  pause
  exit /b 1
)
echo Dung Python: %PY%
echo.

REM ---------- 3. Cai cong cu dong goi ----------
echo Dang cai cong cu dong goi (PyInstaller)...
%PY% -m pip install --upgrade pip >nul
%PY% -m pip install --upgrade pyinstaller uiautomation
if errorlevel 1 (
  echo [!] Cai PyInstaller that bai - kiem tra mang. & pause & exit /b 1
)
echo.

REM ---------- 4. Dong goi thanh 1 file .exe ----------
echo Dang dong goi... (vai phut, xin cho)
rmdir /s /q build >nul 2>&1
del /q NamVietTheoDoi.spec >nul 2>&1
%PY% -m PyInstaller --noconsole --onefile --name NamVietTheoDoi ^
  --add-data "config.json;." ^
  --hidden-import screenshot ^
  agent.py
if not exist "dist\NamVietTheoDoi.exe" (
  echo [!] Dong goi that bai. & pause & exit /b 1
)

REM ---------- 5. Dat ten va chep ra cho de thay ----------
copy /Y "dist\NamVietTheoDoi.exe" "CaiDat_TheoDoiMayTinh.exe" >nul
if exist "%USERPROFILE%\Desktop" copy /Y "dist\NamVietTheoDoi.exe" "%USERPROFILE%\Desktop\CaiDat_TheoDoiMayTinh.exe" >nul
if exist "%USERPROFILE%\OneDrive\Desktop" copy /Y "dist\NamVietTheoDoi.exe" "%USERPROFILE%\OneDrive\Desktop\CaiDat_TheoDoiMayTinh.exe" >nul

echo.
echo ============================================================
echo   XONG!
echo ============================================================
echo File cai dat: %~dp0CaiDat_TheoDoiMayTinh.exe
echo (da chep ra Desktop neu co)
echo.
echo Copy file CaiDat_TheoDoiMayTinh.exe sang may nhan vien,
echo bam dup -^> bam OK dong y -^> phan mem tu cai va chay.
echo.
pause
