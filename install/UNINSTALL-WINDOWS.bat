@echo off
REM ============================================================
REM  AdvAttendance v2.0.1 - Windows uninstall
REM  Removes auto-run, the optional service, the firewall rule
REM  and the shortcuts. Does NOT delete your attendance data.
REM  Run as Administrator for the service step.
REM ============================================================
title AdvAttendance Uninstall
echo.
echo [..] Removing Startup shortcut "AdvAttendance" ...
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttendance.lnk" >nul 2>&1
if not exist "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttendance.lnk" (
  echo [OK] Startup shortcut removed - no more auto-run at logon
) else (
  echo [!] Could not remove the Startup shortcut - delete it manually:
  echo     %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
)

echo [..] Stopping the AdvAttendance service + hub ...
set HERE=%~dp0
powershell -NoProfile -ExecutionPolicy Bypass -File "%HERE%hub-stop.ps1" >nul 2>&1
if errorlevel 1 (
  net stop AdvAttendance /y >nul 2>&1
  sc delete AdvAttendance >nul 2>&1
)
sc query AdvAttendance 2>nul | findstr /i "SERVICE_NAME" >nul 2>&1
if not errorlevel 1 (
  echo [!] The service entry is still listed - run once more as Administrator,
  echo     or reboot (Windows marks it for deletion, gone after restart).
) else (
  echo [OK] Service removed / was not installed
)

echo [..] Removing the firewall rule ...
netsh advfirewall firewall delete-rule name="AdvAttendance" dir=in >nul 2>&1
echo [OK] Firewall rule removed (if it existed)

echo [..] Removing shortcuts ...
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttendance\AdvAttendance Console.lnk" >nul 2>&1
rmdir "%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttendance" >nul 2>&1
echo [OK] Shortcuts removed

echo [..] Removing the installed program folder (Setup.exe install) ...
rmdir /s /q "%LocalAppData%\Programs\AdvAttendance" >nul 2>&1
if not exist "%LocalAppData%\Programs\AdvAttendance" (
  echo [OK] Program folder removed  (a portable copy somewhere else is untouched)
) else (
  echo [i] No installed folder found - this was a portable copy; it stays
)

echo.
echo [OK] AdvAttendance uninstalled.
echo      Attendance data kept in:  %USERPROFILE%\.advattendance
echo      Delete it manually if you want:
echo        rmdir /s /q "%USERPROFILE%\.advattendance"
echo.
pause
exit /b 0
