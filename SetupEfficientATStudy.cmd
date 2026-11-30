@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Set up the existing project environment first.
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 scripts\setup_efficientat_study.py
exit /b %errorlevel%
