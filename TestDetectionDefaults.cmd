@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_detection_defaults.ps1"
if errorlevel 1 pause
endlocal
