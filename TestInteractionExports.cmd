@echo off
cd /d "%~dp0"
if "%~2"=="" (
  echo Usage: TestInteractionExports.cmd "saved hearing result folder" "reviewed detector scores.csv"
  echo File fixtures only. No new model inference, microphone or physical playback.
  exit /b 2
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\test_interaction_exports.ps1" -ResultDirectory "%~1" -ScoresCsv "%~2"
exit /b %errorlevel%
