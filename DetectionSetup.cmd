@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup_detection.ps1"
if errorlevel 1 pause
endlocal
