@echo off
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: TestAdaptiveHearing.cmd "saved adaptive result folder"
  echo This checks saved real scores and controller math. No new AI, microphone or sound.
  exit /b 2
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_adaptive_hearing.ps1" -ResultDirectory "%~1"
exit /b %errorlevel%
