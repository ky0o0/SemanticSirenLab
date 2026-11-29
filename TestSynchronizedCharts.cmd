@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_synchronized_charts.ps1"
if errorlevel 1 pause
endlocal
