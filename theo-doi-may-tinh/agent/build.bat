@echo off
REM Dong goi agent thanh file NamVietTheoDoi.exe (chay tren may Windows co Python 3.9+)
python -m pip install --upgrade pyinstaller uiautomation
python -m PyInstaller --noconsole --onefile --name NamVietTheoDoi agent.py
copy /Y config.json dist\config.json
copy /Y install.bat dist\install.bat
copy /Y uninstall.bat dist\uninstall.bat
echo.
echo Xong. Thu muc dist\ chua: NamVietTheoDoi.exe, config.json, install.bat, uninstall.bat
pause
