@echo off
REM Builds DT Mod Loader on Windows (Python 3.12 from python.org, ticked "Add to PATH").
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv || goto :fail
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt || goto :fail
REM Use our own compiled launcher instead of PyInstaller's stock one (fewer antivirus false positives).
copy /y bootloader\runw.exe .venv\Lib\site-packages\PyInstaller\bootloader\Windows-64bit-intel\runw.exe || goto :fail
python -m pytest -q || goto :fail
pyinstaller --noconfirm --clean dtml.spec || goto :fail
REM Nexus quarantines uploads with a zip inside the zip.
python tools\check_dist.py "dist\DT Mod Loader" || goto :fail
if exist DT_Mod_Loader_v0.1.1.zip del DT_Mod_Loader_v0.1.1.zip
powershell -NoProfile -Command "Compress-Archive -Path \"dist\DT Mod Loader\" -DestinationPath DT_Mod_Loader_v0.1.1.zip"
echo.
echo Done: DT_Mod_Loader_v0.1.1.zip
pause
exit /b 0
:fail
echo Build failed.
pause
exit /b 1
