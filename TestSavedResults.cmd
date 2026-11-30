@echo off
cd /d "%~dp0"
if "%~1"=="" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_saved_results.ps1"
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_saved_results.ps1" -EnvironmentWav "%~1" -MusicWav "%~2" -ResultDirectory "%~3"
)
exit /b %errorlevel%
