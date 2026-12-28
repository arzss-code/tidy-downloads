@echo off
title Install Tidy Downloads Startup

cd /d "%~dp0.."

echo ============================================
echo Install Tidy Downloads to Windows Startup
echo ============================================
echo.
echo This will create a startup shortcut.
echo Tidy Downloads will run in the background, without a window,
echo and check for new files every 10 seconds.
echo.
pause

set PROJECT_DIR=%CD%
set STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SHORTCUT_PATH=%STARTUP_DIR%\Tidy Downloads.lnk

set PYTHONW=
for /f "delims=" %%P in ('where pythonw 2^>nul') do if not defined PYTHONW set PYTHONW=%%P
if not defined PYTHONW (
    echo pythonw.exe was not found. Install Python and add it to PATH first.
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath='%PYTHONW%'; $s.Arguments='src\organizer.py --watch --interval 10'; $s.WorkingDirectory='%PROJECT_DIR%'; $s.Save()"

echo.
if errorlevel 1 (
    echo Failed to create the startup shortcut.
) else (
    echo Startup shortcut created.
)
echo.
pause
