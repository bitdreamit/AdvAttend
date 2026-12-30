; ============================================================
;  AdvAttend v2.3.1 - Setup EXE  (NSIS - the AdvPrint pattern)
;  Build on Windows:  makensis installer\setup.nsi
;  (or just: python scripts\build-all.py  - it runs this step)
;
;  Installs the WHOLE tree to %LOCALAPPDATA%\Programs\AdvAttend,
;  registers Start-at-logon + Start Menu, starts the hub, opens the
;  console. Uninstaller included.
;
;  v2.2.5 UPGRADE-SAFE - why upgrading can no longer be interrupted
;  ------------------------------------------------------------------
;  The field report: "when update new version, uninstall previous
;  version it interrupt to install" with the dialog
;  "Error opening file for writing: ...\AdvAttend\installer\
;   runtime_bz2.pyd".  Cause: the OLD AdvAttend was still running
;  (tray icon, hub window, or a copy started by install-windows.bat),
;  so Windows kept its files locked and the Setup could not replace
;  them.  The fix has five layers:
;    1. RequestExecutionLevel highest - on an admin account the Setup
;       runs elevated, so even an old copy started "as Administrator"
;       can be stopped (user-level kills failed silently before).
;    2. .onInit stops EVERY previous AdvAttend: the optional service,
;       every process running from the old folder, anything listening
;       on port 9236, every process named AdvAttend.exe AND anything
;       whose command line mentions advattend.py (pythonw copies) -
;       via install\hub-stop.ps1, which ships inside the Setup.
;    3. The Install section stops everything AGAIN and wipes the old
;       files first (data lives in ~\.advattend - never touched), so
;       no stale or locked old file can break the copy.
;    4. If something is STILL holding a file, the Setup shows a
;       FRIENDLY window with exact instructions (close the tray icon
;       or restart the PC) and a Retry button - instead of the raw
;       "Error opening file for writing" dialog mid-copy.
;    5. The hub is restarted only if a bundled runtime (or system
;       Python) exists - no more silent Exec failure.
;  ============================================================
!define APP "AdvAttend"
!define VER "2.3.12"
!define PUBLISHER "Bit Dream IT"

Name "${APP} v${VER}"
OutFile "..\dist\AdvAttend-Setup-v${VER}.exe"
Unicode true
ManifestDPIAware true
; v2.2.5: "highest" = admin accounts get a UAC prompt and full rights
; (needed to stop an old elevated copy); normal users install per-user
; exactly as before.
RequestExecutionLevel highest
SetCompressor /SOLID lzma
InstallDir "$LOCALAPPDATA\Programs\${APP}"

!include "MUI2.nsh"
!define MUI_ABORTWARNING
!define MUI_ICON "..\tool\windows\hub\advattend.ico"
!define MUI_UNICON "..\tool\windows\hub\advattend.ico"
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Open the AdvAttend console"
!define MUI_FINISHPAGE_RUN_FUNCTION "RunConsole"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function RunConsole
  SetOutPath "$INSTDIR\install"
  Exec 'wscript.exe "$INSTDIR\install\START-CONSOLE.vbs"'
FunctionEnd

; ------------------------------------------------------------
;  v2.2.5: stop every previous AdvAttend - service, tray, hub,
;  GUI, pythonw copies, any port.  hub-stop.ps1 ships INSIDE the
;  Setup ($PLUGINSDIR), so the fix works even when the old install
;  folder was half-deleted by an earlier uninstall attempt.
; ------------------------------------------------------------
Function StopOldApp
  nsExec::Exec 'powershell -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\hub-stop.ps1" "$INSTDIR"'
  nsExec::Exec 'cmd /c taskkill /F /T /IM AdvAttend.exe'
  Sleep 1500
FunctionEnd

; ------------------------------------------------------------
;  v2.2.5: wipe the OLD program files before copying.  The data
;  folder (~\.advattend) is OUTSIDE $INSTDIR and is never touched.
;  If a file is still locked, show a FRIENDLY retry window instead
;  of the raw "Error opening file for writing" dialog.
; ------------------------------------------------------------
Function WipeOldFiles
  DetailPrint "Stopping the previous AdvAttend (all processes) ..."
  Call StopOldApp
  DetailPrint "Removing old program files - your attendance data is KEPT ..."
  RMDir /r "$INSTDIR\tool"
  RMDir /r "$INSTDIR\install"
  RMDir /r "$INSTDIR\installer"
  RMDir /r "$INSTDIR\docs"
  Delete "$INSTDIR\run_hub.bat"
  Delete "$INSTDIR\run_hub.sh"
  Delete "$INSTDIR\VERSION.txt"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\START-HERE.txt"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\CHANGELOG.md"
wipe_chk1:
  IfFileExists "$INSTDIR\tool\*.*" wipe_locked wipe_chk2
wipe_chk2:
  IfFileExists "$INSTDIR\installer\*.*" wipe_locked wipe_ok
wipe_locked:
  DetailPrint "Some files are still locked by a running AdvAttend ..."
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION \
    "AdvAttend is still running, so Windows keeps its files locked.$\n$\nWhat to do:$\n   1. Click CANCEL below.$\n   2. Look near the CLOCK (bottom-right corner). If you see the$\n      AdvAttend icon, right-click it and choose Exit.$\n      (Or simply restart the PC and run this Setup again.)$\n   3. Run this Setup once more - it will now finish in one go.$\n$\nIf you have just closed AdvAttend, click RETRY to continue." \
    IDRETRY wipe_retry
  Abort "The previous AdvAttend is still running. Close it (tray icon - Exit) or restart the PC, then run Setup again."
wipe_retry:
  Call StopOldApp
  RMDir /r "$INSTDIR\tool"
  RMDir /r "$INSTDIR\install"
  RMDir /r "$INSTDIR\installer"
  RMDir /r "$INSTDIR\docs"
  Goto wipe_chk1
wipe_ok:
FunctionEnd

; v2.2.5: same safe stop before the wizard is even shown
Function .onInit
  InitPluginsDir
  SetOutPath $PLUGINSDIR
  File "/oname=hub-stop.ps1" "..\install\hub-stop.ps1"
  Call StopOldApp
FunctionEnd

Section "Install"
  DetailPrint "AdvAttend v${VER} - upgrading in place (your data is kept) ..."
  Call WipeOldFiles
  SetOutPath "$INSTDIR"
  File /r /x "__pycache__" "..\tool"
  File /r "..\install"
  File /r "..\installer"
  File /r "..\docs"
  File "..\run_hub.bat"
  File "..\run_hub.sh"
  File "..\VERSION.txt"
  File "..\README.md"
  File "..\START-HERE.txt"
  File "..\LICENSE"
  File "..\CHANGELOG.md"

  ; register AUTO-RUN at logon (Startup folder, controllable in
  ; Task Manager > Startup - same as the install-windows.bat flow)
  CreateDirectory "$SMPROGRAMS\${APP}"
  CreateShortCut "$SMPROGRAMS\${APP}\AdvAttend Console.lnk" \
      "wscript.exe" '"$INSTDIR\install\START-CONSOLE.vbs"' \
      "$INSTDIR\tool\windows\hub\advattend.ico"
  CreateShortCut "$SMPROGRAMS\${APP}\Uninstall ${APP}.lnk" \
      "$INSTDIR\install\UNINSTALL-WINDOWS.bat"
  CreateShortCut "$SMSTARTUP\${APP}.lnk" \
      "wscript.exe" '"$INSTDIR\install\START-ADVATTENDANCE.vbs"' \
      "$INSTDIR\tool\windows\hub\advattend.ico"

  ; write the uninstaller registry entries
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "DisplayName" "${APP} v${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "DisplayVersion" "${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "UninstallString" '"$INSTDIR\install\UNINSTALL-WINDOWS.bat"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "DisplayIcon" "$INSTDIR\tool\windows\hub\advattend.ico"

  ; start the hub now (bundled runtime - no Python needed).
  ; v2.2.5: only start what really exists - no more silent failure.
  DetailPrint "Starting the AdvAttend hub ..."
  SetOutPath "$INSTDIR\tool\windows\hub"
  IfFileExists "$INSTDIR\installer\runtime\AdvAttend.exe" hub_rt1 hub_chk2
hub_rt1:
  Exec '"$INSTDIR\installer\runtime\AdvAttend.exe" "$INSTDIR\tool\windows\hub\advattend.py" serve'
  Goto hub_started
hub_chk2:
  IfFileExists "$INSTDIR\installer\runtime\pythonw.exe" 0 hub_syspy
  Exec '"$INSTDIR\installer\runtime\pythonw.exe" "$INSTDIR\tool\windows\hub\advattend.py" serve'
  Goto hub_started
hub_syspy:
  Exec 'pythonw.exe "$INSTDIR\tool\windows\hub\advattend.py" serve'
hub_started:
  DetailPrint "AdvAttend v${VER} installed - open the console and log in."
SectionEnd

Section "Uninstall"
  ; v2.2.5: stop EVERY AdvAttend first so no file is locked, then
  ; remove the folder.  Data in ~\.advattend is always kept.
  DetailPrint "Stopping AdvAttend ..."
  nsExec::Exec 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\install\hub-stop.ps1" "$INSTDIR"'
  nsExec::Exec 'cmd /c taskkill /F /T /IM AdvAttend.exe'
  Sleep 1500
  Delete "$SMSTARTUP\${APP}.lnk"
  RMDir /r "$SMPROGRAMS\${APP}"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"
  RMDir /r "$INSTDIR"
  IfFileExists "$INSTDIR\installer\*.*" 0 un_done
  DetailPrint "Some files were still locked (AdvAttend ran during uninstall)."
  DetailPrint "Restart the PC, then delete: $INSTDIR"
un_done:
  DetailPrint "Your attendance data was KEPT: $PROFILE\.advattend"
SectionEnd
