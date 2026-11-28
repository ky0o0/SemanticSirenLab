@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0scripts\test_java17.ps1" %*
if errorlevel 1 exit /b 1
