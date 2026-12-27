@echo off
rem ============================================================
rem  AdvAttendance v2.0.1 hub - Windows starter (the REAL engine)
rem  Double-click = the hub runs in THIS window (errors stay
rem  visible). Stop it with Ctrl+C or by closing the window.
rem
rem  Uses the BUNDLED runtime first (installer\runtime) - NO
rem  Python install needed. System Python = fallback.
rem
rem  Console : http://127.0.0.1:9236/ui
rem  Health  : http://127.0.0.1:9236/health
rem  Window  : install\START-CONSOLE.vbs  (native window, auto-login)
rem  AutoRun : install\install-windows.bat registers start-at-logon
rem  Full check: python tool\advattendance.py doctor
rem ============================================================
cd /d "%~dp0"
title AdvAttendance hub 2.0.1
echo  AdvAttendance hub 2.0.1 - starting...
echo  Console : http://127.0.0.1:9236/ui
echo  Login   : admin / admin123
echo  Tray    : an AdvAttendance icon appears near the clock
echo            (right-click = Open Console / Restart hub /
echo             Start at logon / Exit)
echo.
if exist "%~dp0installer\runtime\python.exe" (
  echo  [OK] using the BUNDLED runtime - no system Python needed
  "%~dp0installer\runtime\python.exe" "%~dp0tool\windows\hub\advattendance.py" serve %*
  goto done
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0tool\windows\hub\advattendance.py" serve %*
) else (
  python "%~dp0tool\windows\hub\advattendance.py" serve %*
)
:done
echo.
echo [!] The hub exited (code %errorlevel%). Read the message above,
echo    or run the doctor:  install\runtime\python.exe tool\advattendance.py doctor
pause
