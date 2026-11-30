@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_live_workspace.ps1" %*
exit /b %errorlevel%
