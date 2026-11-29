@echo off
powershell -NoProfile -File "%~dp0scripts\reproduce_cached_research.ps1" %*
if errorlevel 1 pause
