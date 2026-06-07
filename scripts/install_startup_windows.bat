@echo off
title Install Tidy Downloads Startup

cd /d "%~dp0.."

echo ============================================
echo Install Tidy Downloads to Windows Startup
echo ============================================
echo.
echo This will create a startup shortcut.
echo Tidy Downloads will run in watch mode after Windows starts.
echo.
pause

set PROJECT_DIR=%CD%
set STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SHORTCUT_PATH=%STARTUP_DIR%\Tidy Downloads.lnk
set TARGET_PATH=%PROJECT_DIR%\scripts\run_watch_windows.bat

powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath='%TARGET_PATH%'; $s.WorkingDirectory='%PROJECT_DIR%'; $s.Save()"

echo.
echo Startup shortcut created.
echo.
pause
