@echo off
rem ============================================================
rem  AdvAttendance - one-click build on Windows (v2.0.0)
rem
rem  Double-click this file, or run from a terminal:
rem     build.cmd                build everything
rem
rem  Needs: Python 3.9+ ONLY  (https://www.python.org - tick
rem  "Add python.exe to PATH").  NO pip packages. NO Node.js.
rem  NO database server. That is the whole point.
rem ============================================================
setlocal

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  echo [X] Python 3 was not found.
  echo     Install it from https://www.python.org/downloads/
  echo     IMPORTANT: tick "Add python.exe to PATH" on the first
  echo     installer page, then run build.cmd again.
  goto :fail
)

echo [i] Using %PY%
%PY% "%~dp0scripts\build-all.py" %*
if errorlevel 1 goto :fail

echo.
echo [OK] Build finished. Artifacts are in the dist\ folder.
set "NOARGS=1"
if not "%~1"=="" set "NOARGS=0"
if "%NOARGS%"=="1" pause
exit /b 0

:fail
echo.
echo [X] Build FAILED - read the message above.
set "NOARGS=1"
if not "%~1"=="" set "NOARGS=0"
if "%NOARGS%"=="1" pause
exit /b 1
