; ============================================================
;  AdvAttendance v2.0.2 - Setup EXE  (NSIS - the AdvPrint pattern)
;  Build on Windows:  makensis installer\setup.nsi
;  (or just: python scripts\build-all.py  - it runs this step)
;
;  Installs the WHOLE tree to %LOCALAPPDATA%\Programs\AdvAttendance,
;  registers Start-at-logon + Start Menu, starts the hub, opens the
;  console. No admin rights. Uninstaller included.
; ============================================================
!define APP "AdvAttendance"
!define VER "2.0.2"
!define PUBLISHER "Bit Dream IT"

Name "${APP} v${VER}"
OutFile "..\dist\AdvAttendance-Setup-v${VER}.exe"
Unicode true
ManifestDPIAware true
RequestExecutionLevel user
SetCompressor /SOLID lzma
InstallDir "$LOCALAPPDATA\Programs\${APP}"

!include "MUI2.nsh"
!define MUI_ABORTWARNING
!define MUI_ICON "..\tool\windows\hub\advattendance.ico"
!define MUI_UNICON "..\tool\windows\hub\advattendance.ico"
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Open the AdvAttendance console"
!define MUI_FINISHPAGE_RUN_FUNCTION "RunConsole"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function RunConsole
  SetOutPath "$INSTDIR\install"
  Exec 'wscript.exe "$INSTDIR\install\START-CONSOLE.vbs"'
FunctionEnd

; stop a hub that is already running so files can be replaced
Function .onInit
  nsExec::Exec 'cmd /c taskkill /F /IM AdvAttendance.exe'
FunctionEnd

Section "Install"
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
  CreateShortCut "$SMPROGRAMS\${APP}\AdvAttendance Console.lnk" \
      "wscript.exe" '"$INSTDIR\install\START-CONSOLE.vbs"' \
      "$INSTDIR\tool\windows\hub\advattendance.ico"
  CreateShortCut "$SMPROGRAMS\${APP}\Uninstall ${APP}.lnk" \
      "$INSTDIR\install\UNINSTALL-WINDOWS.bat"
  CreateShortCut "$SMSTARTUP\${APP}.lnk" \
      "wscript.exe" '"$INSTDIR\install\START-ADVATTENDANCE.vbs"' \
      "$INSTDIR\tool\windows\hub\advattendance.ico"

  ; write the uninstaller registry entries
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "DisplayName" "${APP} v${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "UninstallString" '"$INSTDIR\install\UNINSTALL-WINDOWS.bat"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" \
      "DisplayIcon" "$INSTDIR\tool\windows\hub\advattendance.ico"

  ; start the hub now (bundled runtime - no Python needed)
  SetOutPath "$INSTDIR\tool\windows\hub"
  Exec '"$INSTDIR\installer\runtime\AdvAttendance.exe" \
      "$INSTDIR\tool\windows\hub\advattendance.py" serve'
SectionEnd

Section "Uninstall"
  nsExec::Exec 'cmd /c taskkill /F /IM AdvAttendance.exe'
  Delete "$SMSTARTUP\${APP}.lnk"
  RMDir /r "$SMPROGRAMS\${APP}"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"
  RMDir /r "$INSTDIR"
SectionEnd
