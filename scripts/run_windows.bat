@echo off
title Tidy Downloads

cd /d "%~dp0.."

echo ============================================
echo Tidy Downloads
echo ============================================
echo.
echo Choose mode:
echo 1. Organize once
echo 2. Watch folders automatically
echo 3. Dry run preview
echo 4. Open GUI
echo 5. Run tests
echo.

set /p choice="Enter choice (1/2/3/4/5): "

if "%choice%"=="1" (
    python src\organizer.py
) else if "%choice%"=="2" (
    python src\organizer.py --watch
) else if "%choice%"=="3" (
    python src\organizer.py --dry-run
) else if "%choice%"=="4" (
    python src\gui.py
) else if "%choice%"=="5" (
    python -m unittest discover tests
) else (
    echo Invalid choice.
)

echo.
pause
