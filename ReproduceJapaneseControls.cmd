@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\reproduce_japan_controls.ps1" %*
exit /b %errorlevel%
