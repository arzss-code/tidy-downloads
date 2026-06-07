@echo off
title Build Tidy Downloads EXE

cd /d "%~dp0.."

echo ============================================
echo Build Tidy Downloads EXE
echo ============================================
echo.
echo This requires PyInstaller.
echo If not installed, run:
echo pip install pyinstaller
echo.
pause

pyinstaller --onefile --name tidy-downloads-cli src\organizer.py
pyinstaller --onefile --windowed --name tidy-downloads-gui src\gui.py

echo.
echo Build finished. Check the dist folder.
echo.
pause
