@echo off
title Uninstall Tidy Downloads Startup

set STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SHORTCUT_PATH=%STARTUP_DIR%\Tidy Downloads.lnk

if exist "%SHORTCUT_PATH%" (
    del "%SHORTCUT_PATH%"
    echo Startup shortcut removed.
) else (
    echo Startup shortcut not found.
)

echo.
pause
