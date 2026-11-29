@echo off
"%~dp0.venv-yamnet\Scripts\python.exe" -X utf8 "%~dp0scripts\run_bounded_research.py" --study japan-input-v055 %*
if errorlevel 1 pause
