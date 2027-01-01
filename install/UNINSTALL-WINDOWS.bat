@echo off
REM ============================================================
REM  AdvAttend v2.3.16 - Windows uninstall
REM  Removes auto-run, the optional service, the firewall rule
REM  and the shortcuts. Does NOT delete your attendance data.
REM  Run as Administrator for the service step.
REM ============================================================
title AdvAttend Uninstall
echo.
echo [..] Removing Startup shortcut "AdvAttend" ...
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttend.lnk" >nul 2>&1
if not exist "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AdvAttend.lnk" (
  echo [OK] Startup shortcut removed - no more auto-run at logon
) else (
  echo [!] Could not remove the Startup shortcut - delete it manually:
  echo     %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
)

echo [..] Stopping the AdvAttend service + hub ...
set HERE=%~dp0
REM  v2.2.5: direct image kill FIRST - works even when PowerShell is
REM  blocked by Defender ASR / group policy on corporate machines
taskkill /F /T /IM AdvAttend.exe >nul 2>&1
REM  v2.2.3: stop EVERY process running from the installed folder too
REM  (tray icon, hub window, GUI) - not just the port listener - so
REM  nothing locks the program folder while it is being removed
powershell -NoProfile -ExecutionPolicy Bypass -File "%HERE%hub-stop.ps1" "%LocalAppData%\Programs\AdvAttend" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File "%HERE%hub-stop.ps1" "%HERE%.." >nul 2>&1
if errorlevel 1 (
  net stop AdvAttend /y >nul 2>&1
  sc delete AdvAttend >nul 2>&1
)
sc query AdvAttend 2>nul | findstr /i "SERVICE_NAME" >nul 2>&1
if not errorlevel 1 (
  echo [!] The service entry is still listed - run once more as Administrator,
  echo     or reboot (Windows marks it for deletion, gone after restart).
) else (
  echo [OK] Service removed / was not installed
)

echo [..] Removing the firewall rule ...
netsh advfirewall firewall delete-rule name="AdvAttend" dir=in >nul 2>&1
echo [OK] Firewall rule removed (if it existed)

echo [..] Removing shortcuts ...
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttend\AdvAttend Console.lnk" >nul 2>&1
rmdir "%APPDATA%\Microsoft\Windows\Start Menu\Programs\AdvAttend" >nul 2>&1
echo [OK] Shortcuts removed

echo [..] Removing the installed program folder (Setup.exe install) ...
REM  v2.2.3: retry a few times - a freshly killed process can hold a
REM  file for one more second; if it STILL exists afterwards, the
REM  leftover is harmless (data lives in %USERPROFILE%\.advattend)
set UPROOT=%LocalAppData%\Programs\AdvAttend
rmdir /s /q "%UPROOT%" >nul 2>&1
if exist "%UPROOT%" ( powershell -NoProfile -Command "Start-Sleep -Seconds 2" >nul 2>&1 & rmdir /s /q "%UPROOT%" >nul 2>&1 )
if exist "%UPROOT%" ( powershell -NoProfile -Command "Start-Sleep -Seconds 3" >nul 2>&1 & rmdir /s /q "%UPROOT%" >nul 2>&1 )
if not exist "%UPROOT%" (
  echo [OK] Program folder removed  (a portable copy somewhere else is untouched)
) else (
  echo [i] The folder %UPROOT% is still locked by a running program.
  echo     It is NOT active anymore - restart the PC and delete the
  echo     folder, or just install the new version over it (v2.2.3
  echo     Setup replaces it automatically).
)

echo.
echo [OK] AdvAttend uninstalled.
echo      Attendance data kept in:  %USERPROFILE%\.advattend
echo      Delete it manually if you want:
echo        rmdir /s /q "%USERPROFILE%\.advattend"
echo.
pause
exit /b 0
