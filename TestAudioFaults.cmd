@echo off
powershell -NoProfile -File "%~dp0scripts\test_audio_faults.ps1"
if errorlevel 1 pause
