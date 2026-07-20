@echo off
REM Run the Outlook-Telegram Bridge
cd /d "%~dp0.."
python src/main.py
pause
