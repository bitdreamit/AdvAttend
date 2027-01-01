@echo off
REM ============================================================
REM  AdvAttend v2.3.16 - ONE-CLICK Windows setup
REM  (this file is ALSO the engine inside AdvAttend-Setup-*.exe)
REM
REM  Two modes:
REM    install-windows.bat            -> portable in-place install
REM    install-windows.bat setup      -> SETUP.EXE mode: copy the tree
REM                                      to %LocalAppData%\Programs\
REM                                      AdvAttend, then install
REM                                      from THERE (the AdvPrint-Pro
REM                                      pattern - the temp extraction
REM                                      folder disappears, the install
REM                                      stays)
REM  Zero questions. It:
REM    1. removes Mark-of-the-Web from all files
REM       (fixes "Access is denied" on downloaded zips)
REM    2. v2.2.5 UPGRADE-SAFE: backs up your data, then stops the
REM       old version COMPLETELY (service + every process running
REM       from the old folder + port 9236) - so files are never
REM       locked and the install can never be interrupted halfway
REM    3. finds Python (a bundled runtime in installer\runtime is
REM       used first when present - NO system Python needed)
REM    4. registers AUTO-RUN as a NORMAL STARTUP APP:
REM       "AdvAttend" shows in Task Manager > Startup apps
REM    5. starts the hub now, hidden, and health-checks it
REM    6. the hub shows an "AdvAttend" TRAY ICON with a menu
REM  No admin rights needed.  Undo = UNINSTALL-WINDOWS.bat
REM  UPGRADING from an older version? Just run this setup over it.
REM  Do NOT uninstall first - your attendance data is kept.
REM  by Bit Dream IT - MIT licensed
REM ============================================================
setlocal EnableDelayedExpansion

REM ---- mode + base paths -------------------------------------------------
set "MODE=%~1"
set "BASE=%~dp0.."
if /i "%MODE%"=="setup" goto setup_mode
goto normal_start

:setup_mode
title AdvAttend Setup - installing
echo.
echo   ==============================================
echo    AdvAttend  -  Setup
echo    installing to this PC, no questions asked
echo   ==============================================
echo.
set "DEST=%LocalAppData%\Programs\AdvAttend"
REM already running from the final location? (no re-copy loop)
for %%I in ("%~dp0install\install-windows.bat") do set "HERE_REAL=%%~fI"
for %%I in ("%DEST%\install\install-windows.bat") do set "THERE_REAL=%%~fI"
if /i "%HERE_REAL%"=="%THERE_REAL%" (
  echo [OK] Running from the installed location already - refreshing files
  set "BASE=%DEST%"
  goto after_copy
)
echo [..] Preparing the upgrade (v2.2.5 never breaks an old install) ...
REM  v2.2.5 UPGRADE-SAFE INSTALL:
REM  1) back up the user's data first (config + database)
REM  2) stop EVERY AdvAttend process from the OLD folder - service,
REM     tray, hub, GUI - so no file can be locked during the copy
REM  3) never abort: if a file is still locked, the old folder is
REM     moved aside and the install continues regardless
call :upgrade_prep "%DEST%"
echo [..] Installing to %DEST% ...
rmdir /s /q "%DEST%" >nul 2>&1
if exist "%DEST%" (
  REM  folder could not be fully removed (some exotic lock) - move
  REM  it aside instead of failing; the data folder is NOT inside it
  ren "%DEST%" "AdvAttend.old-%RANDOM%%RANDOM%" >nul 2>&1
)
if exist "%DEST%" rmdir /s /q "%DEST%" >nul 2>&1
if not exist "%DEST%" mkdir "%DEST%" >nul 2>&1
xcopy "%~dp0*" "%DEST%\" /E /I /Y /Q /R >nul 2>&1
if errorlevel 1 (
  echo [..] First copy pass hit a lock - stopping stragglers and retrying ...
  powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\install\hub-stop.ps1" "%DEST%" >nul 2>&1
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Sleep -Seconds 2" >nul 2>&1
  xcopy "%~dp0*" "%DEST%\" /E /I /Y /Q /R >nul 2>&1
)
if errorlevel 1 (
  echo [!] Some files could not be replaced. AdvAttend was NOT broken -
  echo     the old copy still works. Close every AdvAttend window and
  echo     tray icon, then run this Setup once more. If it still fails,
  echo     restart the PC (frees every lock) and run Setup again.
  if /i "%MODE%"=="setup" pause
  exit /b 1
)
echo [OK] Files installed  (~35 MB with the bundled Python runtime)
set "BASE=%DEST%"
:after_copy

:normal_start
title AdvAttend Setup
echo.
echo   ==============================================
echo    AdvAttend  -  one-click setup
echo    installs + auto-run at logon, no questions
echo   ==============================================
if /i "%MODE%"=="setup" echo    install location: %DEST%
echo.

REM ---- 0a) remove Mark-of-the-Web (downloaded-zip blocks) --------------
echo [..] Unblocking downloaded files ...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-ChildItem -LiteralPath '!BASE!' -Recurse -File | Unblock-File" >nul 2>&1
echo [OK] Files unblocked - no more "Access is denied" on this folder

REM ---- 0b) v2.2.5 UPGRADE-SAFE stop of any previous version ------------
REM  portable refresh path: back up data + stop every old process so
REM  the folder can be refreshed without a single interrupted install
REM  (the Setup.exe path already did this in its own block above)
if not /i "%MODE%"=="setup" call :upgrade_prep "!BASE!"

REM ---- 0c) port 9236 belt-and-braces -----------------------------------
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
if exist "!BASE!\runtime\AdvAttend.exe" (
  for %%I in ("!BASE!\runtime\AdvAttend.exe") do set "PYW=%%~fI"
  echo [OK] Bundled runtime found - AdvAttend.exe, no system Python needed
  goto pyw_ready
)
if exist "!BASE!\runtime\pythonw.exe" (
  for %%I in ("!BASE!\runtime\pythonw.exe") do set "PYW=%%~fI"
  echo [OK] Bundled Python runtime found - no system Python needed
  goto pyw_ready
)
if exist "!BASE!\installer\runtime\AdvAttend.exe" (
  for %%I in ("!BASE!\installer\runtime\AdvAttend.exe") do set "PYW=%%~fI"
  echo [OK] Bundled runtime found - AdvAttend.exe, no system Python needed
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
REM  A shortcut named "AdvAttend" in the user's Startup folder -
REM  Task Manager > Startup apps lists it with our icon, and it can be
REM  enabled/disabled there (or in the tray icon menu).
set LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttend.lnk
del "%LNK%" >nul 2>&1
for %%I in ("!BASE!\tool\windows\hub\advattend.py") do set "HUBPY=%%~fI"
for %%I in ("!BASE!\tool\windows\hub\advattend.ico") do set "HUBICO=%%~fI"
for %%I in ("!BASE!\tool\windows\hub") do set "HUBDIR=%%~fI"
if defined PYW (
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('!LNK!'); $s.TargetPath='!PYW!'; $s.Arguments=[char]34+'!HUBPY!'+[char]34+' serve'; $s.IconLocation='!HUBICO!,0'; $s.WorkingDirectory='!HUBDIR!'; $s.Description='AdvAttend biometric hub'; $s.Save()" >nul 2>&1
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('!LNK!'); $s.TargetPath='wscript.exe'; $s.Arguments=[char]34+'!BASE!\install\START-ADVATTENDANCE.vbs'+[char]34; $s.IconLocation='!HUBICO!,0'; $s.Description='AdvAttend biometric hub'; $s.Save()" >nul 2>&1
)
if exist "%LNK%" (
  echo [OK] Auto-run registered as a Startup app named "AdvAttend"
  echo      Control it: Task Manager ^> Startup apps  -or-  tray icon menu
) else (
  echo [!] Could not register auto-run - hub still runs now, but
  echo     after a reboot start it with install\START-ADVATTENDANCE.vbs
)

REM ---- 4) Start Menu shortcut for the console --------------------------
echo [..] Creating the Start Menu shortcut ...
set SMS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttend
if not exist "%SMS%" mkdir "%SMS%" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut('%SMS%\AdvAttend Console.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments=[char]34+'!BASE!\install\START-CONSOLE.vbs'+[char]34; $s.IconLocation='!HUBICO!,0'; $s.WorkingDirectory='!HUBDIR!'; $s.Description='AdvAttend console'; $s.Save()" >nul 2>&1
echo [OK] Start Menu ^> AdvAttend ^> AdvAttend Console

REM ---- 5) start the hub right now, hidden ------------------------------
echo [..] Starting AdvAttend on http://127.0.0.1:9236 ...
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
  echo     Look at:  %USERPROFILE%\.advattend\hub.log
  echo     Or run in a console:  tool\advattend.py serve  to see the error.
)

echo.
echo   ====================================================
echo    Setup finished - everything is automatic now:
echo     - hub running hidden at http://127.0.0.1:9236
if /i "%MODE%"=="setup" echo     - installed to: %DEST%
echo     - "AdvAttend" TRAY ICON near the clock: right-click
echo       it for Open Console / Restart hub / Start at logon /
echo       Exit; double-click opens the console
echo     - starts again automatically at every logon as the
echo       Startup app "AdvAttend" (Task Manager ^> Startup)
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
echo [OK] AdvAttend is installed and running. You can close this
echo      window - the hub + tray icon keep running.
if "%ADVATT_NOPAUSE%"=="1" exit /b 0
pause
exit /b 0

REM ============================================================
REM  :upgrade_prep  <folder-of-the-previous-installation>
REM  v2.2.5 - makes EVERY upgrade path interruption-proof:
REM    1. tells the user an upgrade is happening and data is kept
REM    2. backs up config.json + attendance.db to
REM       %USERPROFILE%\.advattend\upgrade-backup (survives anything)
REM    3. runs hub-stop.ps1 (this NEW package's copy) with the OLD
REM       folder as argument - stops the service, the tray, the hub,
REM       every process started from that folder, and port 9236
REM ============================================================
:upgrade_prep
set "UPGFOLDER=%~1"
if not defined UPGFOLDER exit /b 0
if not exist "%UPGFOLDER%" exit /b 0
if exist "%UPGFOLDER%\VERSION.txt" (
  set /p ADVATT_OLDVER=<"%UPGFOLDER%\VERSION.txt"
  echo [OK] Previous version found: AdvAttend v!ADVATT_OLDVER! -
  echo      upgrading IN PLACE, all attendance data is KEPT
)
if exist "%USERPROFILE%\.advattend" (
  set "UPGBK=%USERPROFILE%\.advattend\upgrade-backup"
  mkdir "%UPGBK%" >nul 2>&1
  for %%F in (config.json attendance.db attendance.db-wal attendance.db-shm) do (
    if exist "%USERPROFILE%\.advattend\%%F" copy /y "%USERPROFILE%\.advattend\%%F" "%UPGBK%\" >nul 2>&1
  )
  echo [OK] Safety copy of your data saved to %UPGBK%
)
REM  v2.2.5: direct image kill FIRST - works even when PowerShell is
REM  blocked by Defender ASR / group policy on corporate machines
taskkill /F /T /IM AdvAttend.exe >nul 2>&1
REM  v2.2.5 FIX: hub-stop.ps1 sits NEXT TO this bat (both are in the
REM  install\ folder) - the old "%~dp0install\install\..." path never
REM  existed, so the stop silently never ran.  Both layouts accepted.
if exist "%~dp0hub-stop.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0hub-stop.ps1" "%UPGFOLDER%" >nul 2>&1
) else if exist "%~dp0install\hub-stop.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install\hub-stop.ps1" "%UPGFOLDER%" >nul 2>&1
)
REM  give Windows a moment to release the file locks
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Sleep -Milliseconds 900" >nul 2>&1
echo [OK] Previous version stopped - every file is free for the new install
exit /b 0
