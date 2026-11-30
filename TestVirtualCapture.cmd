@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_virtual_capture.ps1" %*
exit /b %errorlevel%
