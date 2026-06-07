@echo off
title Tidy Downloads

cd /d "%~dp0.."

echo ============================================
echo Tidy Downloads
echo ============================================
echo.
echo Choose mode:
echo 1. Organize once
echo 2. Watch Downloads automatically
echo 3. Dry run preview
echo.

set /p choice="Enter choice (1/2/3): "

if "%choice%"=="1" (
    python src\organizer.py
) else if "%choice%"=="2" (
    python src\organizer.py --watch
) else if "%choice%"=="3" (
    python src\organizer.py --dry-run
) else (
    echo Invalid choice.
)

echo.
pause
