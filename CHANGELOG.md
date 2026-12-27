# AdvAttendance - changelog

## v2.0.2 - 2026-12-27 (REBUILT FROM ZERO ON THE ADVPRINT PATTERN)

**Field report:** "the self-installing Windows EXE not install ... this
system cannot find the file specified. why not full copy structure from
AdvPrint - clear all, rebuild from zero, simpler AdvPrint pattern."

### Root cause of the broken Setup EXE (proven from the 7-Zip SDK source)
`SfxSetup.cpp` line 346: the SFX module **always prepends `.\` to
RunProgram** (`dirPrefix` defaults to `".\"`). The old config
`RunProgram="cmd /c install\setup-run.bat"` therefore executed
`.\cmd /c install\setup-run.bat` - and `cmd.exe` is NOT inside the
extraction folder, so Windows answered **"The system cannot find the
file specified."** The SDK's own sample works because it launches a
bare exe that IS in the extraction folder.

### The fix
- The SFX payload root now carries `setup-run.bat` and the config runs
  it bare: `RunProgram="setup-run.bat"` (found in the extraction folder
  by the CreateProcess app-dir search - same shape as the SDK sample).
  The bat self-locates via `%~dp0` and hands over to
  `install\install-windows.bat setup`.
- The NSIS route (the AdvPrint Setup EXE pattern) is primary:
  `installer\setup.nsi`, built by `makensis` or by
  `python scripts/build-all.py` on the hub PC.

### Rebuilt from zero on the AdvPrint pattern (extension skipped)
- `tool/windows/hub/` + `tool/unix/hub/` - two byte-identical hub
  copies (synced by the build).
- `scripts/embed_console.py` - the console is EMBEDDED into the hub as
  `CONSOLE_HTML_B64` (AdvPrint mega-string pattern); the hub serves the
  embedded copy first, disk file = dev fallback.
- `installer/setup.nsi` + `installer/stage` - NSIS Setup EXE (AdvPrint
  pattern): installs to `%LOCALAPPDATA%\Programs\AdvAttendance`,
  Start-at-logon + Start Menu shortcuts, starts the hub, opens the
  console, uninstaller included. No admin rights.
- `scripts/build-all.py` - ONE command, 8 simple steps: sync -> embed ->
  compile -> live smoke -> portable + dev zips -> Setup EXE (NSIS, or
  the fixed 7-Zip SFX anywhere else) -> .deb -> SHA256SUMS.
- Linux/Unix: `install/install-unix.sh` (one-click setup,
  `advattendance setup` from the .deb).

## v2.0.1 - 2026-12-27
Setup EXE moved from iexpress (silent rc=1 in the field) to a 7-Zip SFX
build; .deb + install-unix.sh added. Superseded by v2.0.2 (SFX launcher
bug above).

## v2.0.0 - 2026-12-27
First consolidated release: one hub (`tool/advattendance.py`), ONE UI
(`console.html` at /ui), bundled Python 3.11 runtime, Windows
installers, .deb, doctor self-check.
