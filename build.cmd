@echo off
setlocal EnableDelayedExpansion
title AdvAttend v2.2.0 - build (exe + deb + SHA256)

rem ============================================================
rem  AdvAttend - ONE-CLICK BUILD (run on your Windows machine)
rem
rem      build.cmd
rem
rem  Produces in dist\:
rem    AdvAttend-Setup-v2.2.0.exe   (NSIS installer - the correct
rem                                  Windows install tool: proper
rem                                  wizard, per-user install to
rem                                  %LOCALAPPDATA%\Programs\AdvAttend,
rem                                  Start Menu + Startup shortcuts,
rem                                  uninstaller, no admin needed)
rem    AdvAttend-v2.2.0.deb         (Linux package, pure-Python build)
rem    SHA256SUMS-2.2.0.txt
rem
rem  Requirements:
rem    1. Python 3.9+          (python or py on PATH)
rem    2. NSIS (recommended)   winget install NSIS.NSIS
rem       - this makes a REAL Windows installer (like v2.0.2)
rem       - without NSIS the build falls back to the shipped
rem         7-Zip SFX (installer\sfx\7za.exe) - no extra installs
rem ============================================================

cd /d "%~dp0"
set "LOG=build-log.txt"
echo AdvAttend build started %date% %time% > "%LOG%"

rem ---------- 1. find Python ----------
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY (
  where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  echo [X] Python not found on PATH. Install Python 3.9+ from
  echo     https://www.python.org/downloads/  ^(tick "Add to PATH"^)
  echo     ...or: winget install Python.Python.3.11
  pause
  exit /b 1
)
echo [OK] Python: %PY%

rem ---------- 2. find NSIS ----------
set "NSIS="
where makensis >nul 2>nul && set "NSIS=makensis"
if not defined NSIS (
  if exist "%ProgramFiles(x86)%\NSIS\makensis.exe" (
    set "NSIS=%ProgramFiles(x86)%\NSIS\makensis.exe"
  ) else if exist "%ProgramFiles%\NSIS\makensis.exe" (
    set "NSIS=%ProgramFiles%\NSIS\makensis.exe"
  )
)
if defined NSIS (
  echo [OK] NSIS found: !NSIS!  - Setup EXE will be a proper installer
) else (
  echo [!] NSIS not found - the Setup EXE will use the bundled
  echo     7-Zip SFX launcher instead. For the REAL installer run:
  echo         winget install NSIS.NSIS
  echo     ...or download from https://nsis.sourceforge.io/Download
  echo     ^(this build continues with the SFX fallback^)
)

rem ---------- 3. build everything ----------
echo.
echo ============================================================
echo   Building... (smoke test + embed + NSIS/SFX + deb + sums)
echo ============================================================
%PY% scripts\build-all.py %* >> "%LOG%" 2>&1
set "RC=%errorlevel%"
type "%LOG%"
if not "%RC%"=="0" (
  echo.
  echo [X] BUILD FAILED rc=%RC% - see build-log.txt
  pause
  exit /b %RC%
)

rem ---------- 4. result ----------
echo.
echo ============================================================
echo   DONE - your files are in dist\ :
for %%F in (dist\*) do echo     %%F
echo ============================================================
echo   Install on Windows: double-click dist\AdvAttend-Setup-v2.2.0.exe
echo   Install on Linux:   sudo dpkg -i dist/AdvAttend-v2.2.0.deb
echo   Then: advattend setup   (console: http://127.0.0.1:9236/ui)
echo.
pause
exit /b 0
