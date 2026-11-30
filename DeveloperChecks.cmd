@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\developer_checks.ps1" %*
exit /b %errorlevel%
