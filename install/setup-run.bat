@echo off
REM ============================================================
REM  AdvAttendance v2.0.1 - engine for the self-installing
REM  AdvAttendance-Setup-*.exe (7-Zip SFX calls this after
REM  extraction). Sets the installer knobs so no prompt blocks
REM  a windowless run, then hands over to the real installer.
REM ============================================================
set "ADVATT_NOPAUSE=1"
call "%~dp0install-windows.bat" setup
exit /b %errorlevel%
