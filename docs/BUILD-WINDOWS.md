# Building AdvAttend v2.2.5 on Windows

One command:

```text
build.cmd
```

The script finds Python, checks NSIS and runs the full pipeline
(`scripts\build-all.py`), then lists `dist\`. Requirements:

1. **Python 3.9+** on the PATH - python.org installer ("Add to PATH")
   or `winget install Python.Python.3.11`.
2. **NSIS** - strongly recommended for the CORRECT Windows installer
   (real wizard, Program-Files-style per-user install, shortcuts,
   uninstaller - the same tool that made v2.0.2 "just work"):
   `winget install NSIS.NSIS` or
   https://nsis.sourceforge.io/Download
   No NSIS? The build still succeeds with the bundled 7-Zip SFX
   launcher (`installer\sfx\7za.exe` ships IN the tree; nothing to
   install), but prefer NSIS.

Linux/macOS equivalent: `sh build.sh` (the .deb is built in
pure Python there - no dpkg-deb needed).

## The 8 steps

1. **sync hub copies** - `tool\unix\hub` is made byte-identical to
   `tool\windows\hub` (the AdvPrint invariant: both hub copies match).
2. **embed the console** - `scripts\embed_console.py` injects
   `console.html` into BOTH hub copies as `CONSOLE_HTML_B64` (the
   AdvPrint mega-string pattern). The hub serves the embedded console
   from memory; the disk file stays as the dev fallback - edit it and
   re-run `py -3 scripts\embed_console.py`.
3. **syntax gate** - every `.py` byte-compiles (nothing ships broken).
4. **live smoke test** - the hub is started on a RANDOM free port with a
   throwaway data dir and `scripts\smoke_test.py` exercises the real
   API (171 checks). The build verifies /health reports the pid + data
   dir of the hub IT started - an already-installed running hub can
   never be mistaken for the smoke hub (v2.2.5 build-fix).
5. **stage** - the payload file set (Setup EXE payload = .deb payload,
   identical sets; includes tool/devicesync.py + docs/user-guide.html).
6. **Setup EXE** - `dist\AdvAttend-Setup-v2.2.5.exe`:
   - **NSIS first (the AdvPrint pattern):** if `makensis` is found
     (PATH or `C:\Program Files (x86)\NSIS\`), `installer\setup.nsi`
     produces the installer: installs to
     `%LOCALAPPDATA%\Programs\AdvAttend`, Start-at-logon + Start
     Menu shortcuts, starts the hub, opens the console, uninstaller.
     Install NSIS from nsis.sourceforge.io to get this route.
   - **7-Zip SFX fallback (works everywhere, no NSIS needed):**
     `exe = 7zSD.sfx + config.txt + payload.7z` (official LZMA SDK
     module, shipped in `installer\sfx\`).
7. **.deb** - pure-Python ar + tar.gz build (works on Windows,
   macOS, Linux - no dpkg-deb needed). Install with
   `sudo dpkg -i AdvAttend-v2.2.5.deb`, then `advattend setup`.
   dist/ ends up with EXACTLY the two installers + SHA256SUMS - no
   zips (v2.2.5).

## Fixed in v2.2.5 (why the last EXE failed on your PC)

The bundled runtime was still named `AdvAttendance.exe` and the
hidden launchers (`START-*.vbs`) still pointed at `advattendance.py`
- while every other script had been rebranded to `AdvAttend.exe` /
`advattend.py`. Result: "file not found" on first start and a Setup
EXE that could not install correctly. Everything now uses ONE set of
names: `AdvAttend.exe` (runtime), `advattend.py` (hub),
`advattend.ico` (icon), `~\.advattend` (data dir, old dir is
migrated on first run), `installer\setup.nsi` (NSIS, version
auto-synced from VERSION.txt at build time).
8. **SHA256SUMS-2.2.5.txt**.

## Why v2.0.1's Setup EXE failed - and the fix

v2.0.1 packed the EXE as `7zSD.sfx + config + payload` with
`RunProgram="cmd /c install\setup-run.bat"`. Windows showed
**"The system cannot find the file specified."**

Cause, from the LZMA SDK source (`CPP/7zip/Bundles/SFXSetup/SfxSetup.cpp`,
line 346): the module builds the CreateProcess command as
`dirPrefix + RunProgram`, and `dirPrefix` defaults to `".\"`. So the
module really executed `.\cmd /c install\setup-run.bat` - and `cmd.exe`
does not exist in the extraction folder, hence ERROR_FILE_NOT_FOUND.
(The SDK's own sample `RunProgram="7zr.exe b"` works for exactly this
reason: the exe is IN the extraction folder.)

Fix (v2.0.2): the payload root carries `setup-run.bat` and the config
runs it BARE - `RunProgram="setup-run.bat"` - which the CreateProcess
app-dir search finds in the extraction folder. The bat self-locates
with `%~dp0` and hands over to `install\install-windows.bat setup`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| SmartScreen warning on the Setup EXE | More info -> Run anyway (standard for unsigned installers) |
| `makensis is not recognized` | Install NSIS, or let the build use the shipped 7-Zip SFX fallback - both produce the same Setup EXE |
| smoke step says "port ... answers with a DIFFERENT hub" | Another AdvAttend hub is running and somehow owns the port - stop it (tray icon -> Exit) or `python tool\tool.py stop`, then rebuild (this check protects your real data since v2.2.5) |
| Antivirus quarantines a file | Add the project folder to Defender exclusions, re-run |
| `py -3` missing | Install Python from python.org (tick "Add to PATH") |

## Verify the EXE payload

```text
"C:\Program Files\7-Zip\7z.exe" l dist\AdvAttend-Setup-v2.2.5.exe
```
lists the 60+ payload files (tool, install, installer/runtime, docs ... and
`setup-run.bat` at the root - the file the SFX launches).
