@echo off
REM ============================================================
REM  AdvAttendance v2.0.1 - ONE-CLICK Windows setup
REM  (this file is ALSO the engine inside AdvAttendance-Setup-*.exe)
REM
REM  Two modes:
REM    install-windows.bat            -> portable in-place install
REM    install-windows.bat setup      -> SETUP.EXE mode: copy the tree
REM                                      to %LocalAppData%\Programs\
REM                                      AdvAttendance, then install
REM                                      from THERE (the AdvPrint-Pro
REM                                      pattern - the temp extraction
REM                                      folder disappears, the install
REM                                      stays)
REM  Zero questions. It:
REM    1. removes Mark-of-the-Web from all files
REM       (fixes "Access is denied" on downloaded zips)
REM    2. stops any OLD hub still holding port 9236
REM    3. finds Python (a bundled runtime in installer\runtime is
REM       used first when present - NO system Python needed)
REM    4. registers AUTO-RUN as a NORMAL STARTUP APP:
REM       "AdvAttendance" shows in Task Manager > Startup apps
REM    5. starts the hub now, hidden, and health-checks it
REM    6. the hub shows an "AdvAttendance" TRAY ICON with a menu
REM  No admin rights needed.  Undo = UNINSTALL-WINDOWS.bat
REM  by Bit Dream IT - MIT licensed
REM ============================================================
setlocal EnableDelayedExpansion

REM ---- mode + base paths -------------------------------------------------
set "MODE=%~1"
set "BASE=%~dp0.."
if /i "%MODE%"=="setup" goto setup_mode
goto normal_start

:setup_mode
title AdvAttendance Setup - installing
echo.
echo   ==============================================
echo    AdvAttendance  -  Setup
echo    installing to this PC, no questions asked
echo   ==============================================
echo.
set "DEST=%LocalAppData%\Programs\AdvAttendance"
REM already running from the final location? (no re-copy loop)
for %%I in ("%~dp0install\install-windows.bat") do set "HERE_REAL=%%~fI"
for %%I in ("%DEST%\install\install-windows.bat") do set "THERE_REAL=%%~fI"
if /i "%HERE_REAL%"=="%THERE_REAL%" (
  echo [OK] Running from the installed location already - refreshing files
  set "BASE=%DEST%"
  goto after_copy
)
echo [..] Stopping any old copy so files can be replaced ...
netstat -aon 2>nul | findstr /r /c:":9236 .*LISTENING" >nul && for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr /r /c:":9236 .*LISTENING"') do taskkill /F /PID %%a >nul 2>&1
echo [..] Installing to %DEST% ...
rmdir /s /q "%DEST%" >nul 2>&1
mkdir "%DEST%" >nul 2>&1
xcopy "%~dp0*" "%DEST%\" /E /I /Y /Q /R >nul 2>&1
if errorlevel 1 (
  echo [!] Copy failed - install ABORTED. Close other programs and retry.
  pause
  exit /b 1
)
echo [OK] Files installed  (~35 MB with the bundled Python runtime)
set "BASE=%DEST%"
:after_copy

:normal_start
title AdvAttendance Setup
echo.
echo   ==============================================
echo    AdvAttendance  -  one-click setup
echo    installs + auto-run at logon, no questions
echo   ==============================================
if /i "%MODE%"=="setup" echo    install location: %DEST%
echo.

REM ---- 0a) remove Mark-of-the-Web (downloaded-zip blocks) --------------
echo [..] Unblocking downloaded files ...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-ChildItem -LiteralPath '!BASE!' -Recurse -File | Unblock-File" >nul 2>&1
echo [OK] Files unblocked - no more "Access is denied" on this folder

REM ---- 0b) stop any OLD hub holding port 9236 --------------------------
echo [..] Checking port 9236 for an old hub ...
set OLDKILL=
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr /r /c:":9236 .*LISTENING"') do (
  taskkill /F /PID %%a >nul 2>&1 && set OLDKILL=1
)
if defined OLDKILL (
  echo [OK] Old hub process stopped - port 9236 is now free
) else (
  echo [OK] Port 9236 was already free
)

REM ---- 1) Python: BUNDLED runtime first, system Python = fallback ------
set PYW=
if exist "!BASE!\runtime\AdvAttendance.exe" (
  for %%I in ("!BASE!\runtime\AdvAttendance.exe") do set "PYW=%%~fI"
  echo [OK] Bundled runtime found - AdvAttendance.exe, no system Python needed
  goto pyw_ready
)
if exist "!BASE!\runtime\pythonw.exe" (
  for %%I in ("!BASE!\runtime\pythonw.exe") do set "PYW=%%~fI"
  echo [OK] Bundled Python runtime found - no system Python needed
  goto pyw_ready
)
if exist "!BASE!\installer\runtime\AdvAttendance.exe" (
  for %%I in ("!BASE!\installer\runtime\AdvAttendance.exe") do set "PYW=%%~fI"
  echo [OK] Bundled runtime found - AdvAttendance.exe, no system Python needed
  goto pyw_ready
)
if exist "!BASE!\installer\runtime\pythonw.exe" (
  for %%I in ("!BASE!\installer\runtime\pythonw.exe") do set "PYW=%%~fI"
  echo [OK] Bundled Python runtime found - no system Python needed
  goto pyw_ready
)
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY (
  python --version >nul 2>&1 && set PY=python
)
if not defined PY (
  echo [!] Python 3 was not found on this PC.
  echo     Keep the FULL package unzipped: installer\runtime\pythonw.exe
  echo     is the bundled runtime. Or install Python from python.org.
  if /i "%MODE%"=="setup" pause
  if not /i "%MODE%"=="setup" start https://www.python.org/downloads/
  if not /i "%MODE%"=="setup" pause
  exit /b 1
)
echo [OK] Python found  -  !PY!

REM ---- 2) resolve pythonw.exe FULL path (skip if bundled runtime) ------
REM  The Startup shortcut runs pythonw directly - no console window,
REM  and Windows script hosts are often blocked by Defender ASR /
REM  group policy on company machines.
if defined PYW goto pyw_ready
set PYEXE=
set PYW=
for /f "delims=" %%p in ('%PY% -c "import sys;print(sys.executable)"') do set PYEXE=%%p
if defined PYEXE (
  set "PYW=!PYEXE:python.exe=pythonw.exe!"
  if not exist "!PYW!" set "PYW="
)
if not defined PYW (
  for /f "delims=" %%p in ('where pythonw.exe 2^>nul') do if not defined PYW set "PYW=%%p"
)
if defined PYW (
  echo [OK] pythonw resolved:  !PYW!
) else (
  echo [..] pythonw path not resolved - Startup shortcut will use the .vbs launcher
)
:pyw_ready

REM ---- 3) AUTO-RUN as a normal STARTUP APP (visible + controllable) ----
REM  A shortcut named "AdvAttendance" in the user's Startup folder -
REM  Task Manager > Startup apps lists it with our icon, and it can be
REM  enabled/disabled there (or in the tray icon menu).
set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttendance.lnk
del "%LNK%" >nul 2>&1
for %%I in ("!BASE!\tool\windows\hub\advattendance.py") do set "HUBPY=%%~fI"
for %%I in ("!BASE!\tool\windows\hub\advattendance.ico") do set "HUBICO=%%~fI"
for %%I in ("!BASE!\tool\windows\hub") do set "HUBDIR=%%~fI"
if defined PYW (
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('!LNK!'); $s.TargetPath='!PYW!'; $s.Arguments=[char]34+'!HUBPY!'+[char]34+' serve'; $s.IconLocation='!HUBICO!,0'; $s.WorkingDirectory='!HUBDIR!'; $s.Description='AdvAttendance biometric hub'; $s.Save()" >nul 2>&1
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('!LNK!'); $s.TargetPath='wscript.exe'; $s.Arguments=[char]34+'!BASE!\install\START-ADVATTENDANCE.vbs'+[char]34; $s.IconLocation='!HUBICO!,0'; $s.Description='AdvAttendance biometric hub'; $s.Save()" >nul 2>&1
)
if exist "%LNK%" (
  echo [OK] Auto-run registered as a Startup app named "AdvAttendance"
  echo      Control it: Task Manager ^> Startup apps  -or-  tray icon menu
) else (
  echo [!] Could not register auto-run - hub still runs now, but
  echo     after a reboot start it with install\START-ADVATTENDANCE.vbs
)

REM ---- 4) Start Menu shortcut for the console --------------------------
echo [..] Creating the Start Menu shortcut ...
set SMS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttendance
if not exist "%SMS%" mkdir "%SMS%" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('%SMS%\AdvAttendance Console.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments=[char]34+'!BASE!\install\START-CONSOLE.vbs'+[char]34; $s.IconLocation='!HUBICO!,0'; $s.WorkingDirectory='!HUBDIR!'; $s.Description='AdvAttendance console'; $s.Save()" >nul 2>&1
echo [OK] Start Menu ^> AdvAttendance ^> AdvAttendance Console

REM ---- 5) start the hub right now, hidden ------------------------------
echo [..] Starting AdvAttendance on http://127.0.0.1:9236 ...
if defined PYW (
  start "" "!PYW!" "!HUBPY!" serve
) else (
  wscript.exe "!BASE!\install\START-ADVATTENDANCE.vbs"
)

REM ---- 6) health check, up to 8 seconds --------------------------------
set UP=
for /l %%i in (1,1,8) do (
  if not defined UP (
    timeout /t 1 /nobreak >nul
    curl -s http://127.0.0.1:9236/health 2>nul | findstr /c:"version" >nul 2>&1 && set UP=1
  )
)
if defined UP (
  echo [OK] Hub is running - health check passed
) else (
  echo [!] Health check FAILED.
  echo     Look at:  %USERPROFILE%\.advattendance\hub.log
  echo     Or run in a console:  tool\advattendance.py serve  to see the error.
)

echo.
echo   ====================================================
echo    Setup finished - everything is automatic now:
echo     - hub running hidden at http://127.0.0.1:9236
if /i "%MODE%"=="setup" echo     - installed to: %DEST%
echo     - "AdvAttendance" TRAY ICON near the clock: right-click
echo       it for Open Console / Restart hub / Start at logon /
echo       Exit; double-click opens the console
echo     - starts again automatically at every logon as the
echo       Startup app "AdvAttendance" (Task Manager ^> Startup)
echo     - console auto-logs in with the hub token (no password)
echo    Remove auto-run anytime:  install\UNINSTALL-WINDOWS.bat
echo   ====================================================
echo.

if /i "%MODE%"=="setup" goto setup_finish
echo   Open the console now?  (login admin / admin123 the first time)
set OPENUI=
set /p OPENUI=  Type Y and press Enter to open it: 
if /i "%OPENUI%"=="Y" wscript.exe "!BASE!\install\START-CONSOLE.vbs"
pause
exit /b 0

:setup_finish
REM  Installer knobs (set by setup-run.bat / the Setup EXE / tests):
REM    ADVATT_NOPAUSE=1   -> never block on "press any key"
REM    ADVATT_AUTOOPEN=0  -> do not auto-open the console here
if not "%ADVATT_AUTOOPEN%"=="0" (
  echo [..] Opening the console for you ...
  wscript.exe "!BASE!\install\START-CONSOLE.vbs"
)
echo.
echo [OK] AdvAttendance is installed and running. You can close this
echo      window - the hub + tray icon keep running.
if "%ADVATT_NOPAUSE%"=="1" exit /b 0
pause
exit /b 0
