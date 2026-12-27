# AdvAttendance v2.0.2

Biometric attendance hub (human + AI bot check-in devices) with an
embedded web console, SQLite storage and auto-start. Built on the
**AdvPrint pattern** (extension skipped).

## The tree (AdvPrint pattern)

    tool/windows/hub/    the hub + console + tray (Windows copy)
    tool/unix/hub/       byte-identical copy (synced by the build)
    installer/runtime/   embedded Python 3.11 (Windows) - no install needed
    installer/setup.nsi  NSIS Setup EXE script (the AdvPrint pattern)
    installer/sfx/       official 7-Zip SFX module (no-NSIS fallback)
    install/             install-windows.bat, setup-run.bat,
                         install-unix.sh, START-*.vbs, hub-stop.ps1
    scripts/             build-all.py, embed_console.py, smoke_test.py
    docs/                BUILD-WINDOWS.md, API.md

## Use it

**Windows - the easy way:** run `AdvAttendance-Setup-v2.0.2.exe`
(one file: installs, auto-runs at logon, opens the console - no Python
needed, no admin rights). Undo: `install\UNINSTALL-WINDOWS.bat`.

**Portable:** unzip, double-click `run_hub.bat` (or
`install\install-windows.bat` to register auto-run + Start Menu).

**Linux / macOS:** `sh install/install-unix.sh` (auto-start, health
check) - or on Debian/Ubuntu: `sudo dpkg -i AdvAttendance-v2.0.2.deb`
then `advattendance setup`.

**Console:** http://127.0.0.1:9236/ui - first login `admin` / `admin123`.

## Build (one command)

    Windows:  build.cmd        (py -3 scripts\build-all.py)
    Anywhere: python3 scripts/build-all.py

Steps: sync hub copies -> embed console -> compile gate -> live smoke
-> portable + dev zips -> **Setup EXE** (NSIS if makensis exists - the
AdvPrint way; otherwise the shipped 7-Zip SFX module) -> .deb ->
SHA256SUMS. MIT licensed - Bit Dream IT.
