@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if errorlevel 1 (
    echo Python Launcher (py) tidak ditemukan. Instal Python 3.10 atau lebih baru.
    pause
    exit /b 1
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    echo Inno Setup 6 tidak ditemukan.
    echo Instal dari https://jrsoftware.org/isinfo.php lalu jalankan ulang script ini.
    pause
    exit /b 1
)

echo [1/3] Memasang dependensi build...
py -m pip install --upgrade pip
if errorlevel 1 goto build_failed
py -m pip install -r requirements.txt
if errorlevel 1 goto build_failed

echo [2/3] Membangun aplikasi ke folder staging sementara...
if exist build rmdir /s /q build
if exist release rmdir /s /q release
mkdir release
py -m PyInstaller --noconfirm --clean --windowed --onedir --name SilikaPlantManager --distpath build\staging --workpath build\pyinstaller-work --specpath build app.py
if errorlevel 1 goto build_failed

echo [3/3] Membungkus aplikasi menjadi installer Windows...
"%ISCC%" installer.iss
if errorlevel 1 goto build_failed

echo.
echo Berhasil. Installer tersedia di:
echo %CD%\release\SilikaPlantManager-Setup.exe
echo Bagikan file installer tersebut saja, bukan folder build\staging.
pause
exit /b 0

:build_failed
echo.
echo Build installer gagal. Periksa pesan error di atas.
pause
exit /b 1
