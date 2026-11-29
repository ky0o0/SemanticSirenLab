@echo off
powershell -NoProfile -File "%~dp0scripts\test_backend_failure.ps1" %*
if errorlevel 1 pause
