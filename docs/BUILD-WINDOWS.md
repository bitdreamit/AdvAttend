# Building AdvAttendance on Windows

**Needs: Python 3.9+ ONLY.** No pip packages, no Node.js, no compiler,
no database server, no NSIS. That is the whole point of the pattern.

The delivered **FULL** zips already bundle the embedded Python 3.11
runtime (`installer\runtime\` - python.exe, pythonw.exe,
AdvAttendance.exe, python311.zip, SQLite + SSL). A machine with the
FULL zip needs NO Python install at all: unzip, double-click
`install\install-windows.bat` or `run_hub.bat`, done. Building from
source is only needed when you changed the code.

## Steps

1. Install Python from https://www.python.org/downloads/
   - On the FIRST installer page tick **"Add python.exe to PATH"**.
   - (If the FULL zip's `installer\runtime\` is still in the tree, the
     build bundles it again and the result stays FULL ready-to-run.)
2. Get the source tree (unzip `AdvAttendance-v2.0.0-source.zip`).
3. Double-click **`build.cmd`**.

The build:

0. **Self-unblocks** the tree (Windows only): every file downloaded
   with a browser carries Mark-of-the-Web, and Defender/SmartScreen
   then BLOCKS reading the `.vbs` files during staging - the old
   "[Errno 13] Permission denied on START-*.vbs" build failure. The
   build now removes the marks itself first (same `Unblock-File` the
   one-click installer runs).
1. Verifies the complete file list (fails loudly and names what is
   missing - never re-extract a partial tree over an old one).
2. Byte-compiles every `.py` (a syntax error fails the build with the
   exact file and line).
3. Sanity-parses `console.html` (THE ONE UI must be complete).
4. Imports the hub module and runs the offline **doctor** checks on a
   scratch data folder in the SYSTEM temp directory (never inside
   `dist\`), then closes the database and releases every file handle
   before anything is deleted.
5. Stages + packages with scanner-safe copies (`copy2_safe`: retry ->
   unblock -> raw byte copy, so a Defender file lock can never abort
   the build), bundling `installer\runtime` when present:
   - `dist\AdvAttendance-v2.0.0-portable.zip` - what users run
     (FULL: works with zero Python installed)
   - `dist\AdvAttendance-v2.0.0-source.zip` - source snapshot (also
     keeps the runtime so the next build stays FULL)
   - `dist\SHA256SUMS-2.0.0.txt`

## If the build fails

| Message | Fix |
|---|---|
| `Python 3 was not found` | Install Python, tick "Add to PATH", reopen the terminal |
| `your source tree is MISSING ...` | Re-extract the full source zip; do not mix versions |
| `byte-compilation failed` | Read the syntax error above it - fix the named file |
| `[Errno 13] Permission denied` on `.vbs` files | v2.0.0 fixes this itself (self-unblock + `copy2_safe`). If you still see it: the file is being QUARANTINED - open Windows Security > Protection history, allow the file, or add the project folder to Defender exclusions, then re-run |
| `could not delete dist\...` | Only if ANOTHER program holds `dist\` open (Explorer preview pane, 7-Zip, a terminal cd'd into it). Close it and re-run. The build's own doctor scratch lives in `%TEMP%` and never blocks the build |
| Antivirus quarantined a file | Add the project folder to Defender exclusions, re-run |

## Run the result

Unzip `AdvAttendance-v2.0.0-portable.zip` anywhere and double-click
`install\install-windows.bat` (one-click: auto-run + tray + hidden
start) or `run_hub.bat` (visible console window). The hub keeps its
data in `%USERPROFILE%\.advattendance\` (config.json + attendance.db).
Set `ADVATT_DATA` to move it.

## Verify a package

```text
py -3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" dist\AdvAttendance-v2.0.0-portable.zip
```
Compare with `dist\SHA256SUMS-2.0.0.txt`.

## About the embedded runtime

`installer\runtime\` = the official **python.org embeddable
distribution 3.11.9 (amd64)**, unmodified, plus one file:
`AdvAttendance.exe` (a copy of `pythonw.exe`) so Task Manager shows
"AdvAttendance" instead of "pythonw" and the Startup shortcut carries
the product icon. It is pure stdlib - the hub needs zero pip packages,
so the runtime needs no site-packages setup.

## Linux / macOS

`python3 scripts/build-all.py` does the same job. Start with
`./run_hub.sh`.
