@echo off
cd /d "%~dp0"
set "ADVATT_NOPAUSE=1"
call "%~dp0install\install-windows.bat" setup
exit /b %errorlevel%
