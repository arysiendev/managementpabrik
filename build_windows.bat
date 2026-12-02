@echo off
cd /d "%~dp0"
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --name SilikaPlantManager app.py
echo.
echo Build selesai. File EXE ada di folder dist.
pause
