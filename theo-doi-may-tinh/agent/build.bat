@echo off
REM Buoc 1: Dong goi agent thanh NamVietTheoDoi.exe (chay tren may Windows co Python 3.9+)
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller uiautomation
python -m PyInstaller --noconsole --onefile --name NamVietTheoDoi agent.py
copy /Y config.json dist\config.json
copy /Y install.bat dist\install.bat
copy /Y uninstall.bat dist\uninstall.bat
echo.
echo Da tao: dist\NamVietTheoDoi.exe
echo.
echo Buoc 2 (khuyen dung): tao bo cai Setup.exe -^> chay installer\build_installer.bat
echo    (can cai Inno Setup 6 - mien phi tai https://jrsoftware.org/isdl.php)
echo Hoac cai thu cong khong can bo cai: dung dist\install.bat
pause
