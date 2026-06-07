@echo off
title Tidy Downloads Watch Mode

cd /d "%~dp0.."

python src\organizer.py --watch
pause
