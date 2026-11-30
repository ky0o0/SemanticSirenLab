@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_session_bridge.ps1" %*
exit /b %errorlevel%
