@echo off
REM Build EasySMX D10 Controller Tester jadi file .exe (Windows)
REM Butuh: Python 3.10+ dan PyInstaller (pip install pyinstaller pygame)
REM Hasil: dist\EasySMX-D10-Tester.exe

pip install pygame pyinstaller
pyinstaller --onefile --windowed --name "EasySMX-D10-Tester" main.py
echo.
echo Selesai! File .exe ada di folder dist\
pause
