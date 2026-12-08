@echo off
rem Start Sinan on native Windows. Double-click this file, or run: start.bat --data-dir "D:\SinanData"
setlocal
set "PY="
where py >/dev/null 2>/dev/null && set "PY=py -3"
if not defined PY where python >/dev/null 2>/dev/null && set "PY=python"
if not defined PY (
  echo Sinan needs Python 3.10 or newer.
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
  echo then run start.bat again.
  pause
  exit /b 1
)
%PY% "%~dp0launcher.py" %*
if errorlevel 1 pause
