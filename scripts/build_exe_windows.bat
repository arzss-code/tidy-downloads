@echo off
title Build Tidy Downloads EXE

cd /d "%~dp0.."

echo ============================================
echo Build Tidy Downloads EXE (Optimized)
echo ============================================
echo.
echo Creating isolated virtual environment...
python -m venv venv-build

echo Activating virtual environment...
call venv-build\Scripts\activate.bat

echo Installing strict dependencies...
pip install pyinstaller pystray pillow

venv-build\Scripts\python.exe -m PyInstaller --noconfirm --onefile --icon=scripts\icon.ico --version-file=scripts\version_info.txt --add-data "config\rules.json;config" --name tidy-downloads-cli src\organizer.py

echo.
echo Building GUI version...
venv-build\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --icon=scripts\icon.ico --version-file=scripts\version_info.txt --add-data "config\rules.json;config" --name tidy-downloads-gui src\gui.py

echo Cleaning up virtual environment...
call venv-build\Scripts\deactivate.bat
rmdir /s /q venv-build

echo.
echo Build finished. Check the dist folder.
echo.
pause
