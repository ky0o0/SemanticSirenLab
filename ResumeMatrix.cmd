@echo off
cd /d "%~dp0"
if "%~1"=="" (
 echo Usage: ResumeMatrix.cmd experiments/your-interrupted-suite
 exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0scripts\resume_matrix.py" --previous "%~1"
if errorlevel 1 pause
