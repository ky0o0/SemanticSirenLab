@echo off
setlocal
if "%~1"=="" (
  echo Drag the SemanticSirenLab-presets ZIP onto this command file.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\restore_preset_audio.ps1" -AudioPack "%~1"
if errorlevel 1 pause
endlocal
