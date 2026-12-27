# Building AdvAttendance v2.0.2 on Windows

One command:

```text
build.cmd
```

(equals `py -3 scripts\build-all.py`). Requirements: Python 3.9+
(`py -3`) on the PATH. Everything else is IN the tree: the embedded
Python 3.11 runtime, the NSIS script, the 7-Zip SFX module.

## The 8 steps

1. **sync hub copies** - `tool\unix\hub` is made byte-identical to
   `tool\windows\hub` (the AdvPrint invariant: both hub copies match).
2. **embed the console** - `scripts\embed_console.py` injects
   `console.html` into BOTH hub copies as `CONSOLE_HTML_B64` (the
   AdvPrint mega-string pattern). The hub serves the embedded console
   from memory; the disk file stays as the dev fallback - edit it and
   re-run `py -3 scripts\embed_console.py`.
3. **syntax gate** - every `.py` byte-compiles (nothing ships broken).
4. **live smoke test** - the hub is started against a throwaway data
   dir and `scripts\smoke_test.py` exercises the real API. If port
   9236 is taken (a live hub), the step warns and continues.
5. **stage + package** - `dist\AdvAttendance-v2.0.2-portable.zip` and
   `dist\AdvAttendance-v2.0.2-dev.zip` (+ scripts, setup.nsi).
6. **Setup EXE** - `dist\AdvAttendance-Setup-v2.0.2.exe`:
   - **NSIS first (the AdvPrint pattern):** if `makensis` is found
     (PATH or `C:\Program Files (x86)\NSIS\`), `installer\setup.nsi`
     produces the installer: installs to
     `%LOCALAPPDATA%\Programs\AdvAttendance`, Start-at-logon + Start
     Menu shortcuts, starts the hub, opens the console, uninstaller.
     Install NSIS from nsis.sourceforge.io to get this route.
   - **7-Zip SFX fallback (works everywhere, no NSIS needed):**
     `exe = 7zSD.sfx + config.txt + payload.7z` (official LZMA SDK
     module, shipped in `installer\sfx\`).
7. **.deb** - `dpkg -i`, then `advattendance setup` (Linux only).
8. **SHA256SUMS-2.0.2.txt**.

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
| smoke step says port 9236 busy | Your live hub holds the port; stop it (tray icon -> Exit) for a 100%-clean run, or ignore the warning |
| Antivirus quarantines a file | Add the project folder to Defender exclusions, re-run |
| `py -3` missing | Install Python from python.org (tick "Add to PATH") |

## Verify the EXE payload

```text
"C:\Program Files\7-Zip\7z.exe" l dist\AdvAttendance-Setup-v2.0.2.exe
```
lists the 60+ payload files (tool, install, installer/runtime, ... and
`setup-run.bat` at the root - the file the SFX launches).
