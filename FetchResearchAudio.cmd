@echo off
setlocal
pushd "%~dp0"
if not exist ".venv-yamnet\Scripts\python.exe" (
  echo Run DetectionSetup.cmd first. No system configuration was changed.
  popd
  exit /b 2
)
".venv-yamnet\Scripts\python.exe" -X utf8 scripts\fetch_target_corpus_v053.py --fetch --managed
set "lab_fetch_exit=%errorlevel%"
popd
exit /b %lab_fetch_exit%
