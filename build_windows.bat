@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if errorlevel 1 goto build_failed

set "PYTHON_EXE="
if defined SPMP_PYTHON_EXE set "PYTHON_EXE=%SPMP_PYTHON_EXE%"

if not defined PYTHON_EXE (
    where py >nul 2>&1
    if not errorlevel 1 (
        for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%I"
    )
)

if not defined PYTHON_EXE (
    for /f "delims=" %%I in ('where python 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%I"
)

if not defined PYTHON_EXE (
    echo Python tidak ditemukan.
    echo Instal Python 3.10 atau lebih baru versi 64-bit, lalu aktifkan Add Python to PATH.
    goto build_failed
)

echo Python terdeteksi: "%PYTHON_EXE%"
"%PYTHON_EXE%" -c "import struct,sys; print('Versi Python: '+sys.version.split()[0]+' ('+str(struct.calcsize('P')*8)+'-bit)'); raise SystemExit(0 if sys.version_info >= (3,10) and struct.calcsize('P') == 8 else 1)"
if errorlevel 1 (
    echo Build memerlukan Python 3.10 atau lebih baru versi 64-bit.
    goto build_failed
)

"%PYTHON_EXE%" -c "import tkinter,sqlite3; print('Tkinter dan SQLite tersedia.')"
if errorlevel 1 (
    echo Instalasi Python tidak memiliki Tkinter. Jalankan installer Python dan pastikan Tcl/Tk diaktifkan.
    goto build_failed
)

set "ISCC="
if defined ISCC_EXE if exist "%ISCC_EXE%" set "ISCC=%ISCC_EXE%"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if not defined ISCC (
    for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do if not defined ISCC set "ISCC=%%I"
)

if not defined ISCC (
    echo Inno Setup 6 tidak ditemukan.
    echo Instal dari https://jrsoftware.org/isinfo.php lalu jalankan ulang script ini.
    echo Jika terpasang di lokasi khusus, set variabel ISCC_EXE ke lokasi ISCC.exe.
    goto build_failed
)

echo Inno Setup ditemukan: "%ISCC%"

set "BUILD_ENV=%CD%\.venv-build"
set "BUILD_PYTHON=%BUILD_ENV%\Scripts\python.exe"

if not exist "%BUILD_PYTHON%" (
    if exist "%BUILD_ENV%" rmdir /s /q "%BUILD_ENV%"
    echo Membuat virtual environment build...
    "%PYTHON_EXE%" -m venv "%BUILD_ENV%"
    if errorlevel 1 goto build_failed
)

echo [1/4] Memasang dependensi build...
"%BUILD_PYTHON%" -m pip install --disable-pip-version-check --upgrade pip
if errorlevel 1 goto build_failed
"%BUILD_PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto build_failed

echo [2/4] Memeriksa sintaks dan menjalankan unit test...
"%BUILD_PYTHON%" -m compileall -q app.py database.py tests
if errorlevel 1 goto build_failed
"%BUILD_PYTHON%" -m unittest discover -s tests -v
if errorlevel 1 goto build_failed

echo [3/4] Membangun aplikasi ke folder staging sementara...
if exist "build\staging" rmdir /s /q "build\staging"
if exist "build\pyinstaller-work" rmdir /s /q "build\pyinstaller-work"
if exist "build\staging" goto build_failed
if exist "build\pyinstaller-work" goto build_failed
if not exist "build" mkdir "build"
if not exist "release" mkdir "release"
if exist "release\SilikaPlantManager-Setup.exe" del /f /q "release\SilikaPlantManager-Setup.exe"

"%BUILD_PYTHON%" -m PyInstaller --noconfirm --clean --windowed --onedir --name SilikaPlantManager --distpath "build\staging" --workpath "build\pyinstaller-work" --specpath "build" "app.py"
if errorlevel 1 goto build_failed

if not exist "build\staging\SilikaPlantManager\SilikaPlantManager.exe" (
    echo File aplikasi hasil PyInstaller tidak ditemukan.
    goto build_failed
)

echo [4/4] Membungkus aplikasi menjadi installer Windows...
"%ISCC%" "installer.iss"
if errorlevel 1 goto build_failed

if not exist "release\SilikaPlantManager-Setup.exe" (
    echo File installer tidak ditemukan setelah Inno Setup selesai.
    goto build_failed
)

for %%F in ("release\SilikaPlantManager-Setup.exe") do if %%~zF LEQ 0 goto build_failed

echo.
echo BUILD BERHASIL.
echo Installer tersedia di:
echo %CD%\release\SilikaPlantManager-Setup.exe
echo Bagikan file installer tersebut saja, bukan folder build\staging.
if /i "%SPMP_CI%"=="true" exit /b 0
pause
exit /b 0

:build_failed
echo.
echo BUILD INSTALLER GAGAL. Periksa pesan error di atas.
if /i not "%SPMP_CI%"=="true" pause
exit /b 1
