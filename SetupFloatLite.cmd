@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0scripts\setup_float_litert.ps1" %*
if errorlevel 1 exit /b 1
