@echo off
REM ============================================================
REM  AdvAttend v2.3.12 - engine for the self-installing
REM  AdvAttend-Setup-*.exe (7-Zip SFX calls this after
REM  extraction). Sets the installer knobs so no prompt blocks
REM  a windowless run, then hands over to the real installer.
REM ============================================================
set "ADVATT_NOPAUSE=1"
call "%~dp0install-windows.bat" setup
exit /b %errorlevel%
