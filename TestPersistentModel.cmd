@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_persistent_model.ps1" %*
exit /b %errorlevel%
