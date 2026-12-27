# AdvAttendance - Changelog

## v2.0.0 - 2026-12-27 (THE CONTROLLER RELEASE)

**BUILD FIX + FULL PORTABLE (field report: "Permission denied on
START-*.vbs" during build-all on Windows)**
- Root cause: zips downloaded with a browser carry Mark-of-the-Web;
  Windows Defender/SmartScreen then blocks READING the .vbs files during
  staging. `scripts/build-all.py` now (0) self-unblocks the whole tree
  first (Unblock-File, same as install-windows.bat), and (5) stages every
  file with `copy2_safe` - retry -> unblock -> raw byte copy - so a
  scanner file-lock can never abort the build.
- FULL PORTABLE: the delivered zips now bundle the official python.org
  embedded Python 3.11.9 runtime (amd64) in `installer\runtime\` +
  `AdvAttendance.exe` (renamed pythonw.exe, the AdvPrint-Pro pattern) -
  the target PC needs NO Python install: unzip, double-click
  `install\install-windows.bat`. `run_hub.bat` also prefers the bundled
  runtime. Builds stay FULL: the source zip keeps the runtime too.

v1.0.0 had the hub engine but missed the AdvPrint-Pro controller layer:
no menu, no auto-run setup, no installer, no service. v2.0.0 completes the
pattern - every premium feature the owner asked for:

**NEW: Windows tray icon with a control menu** (`tool/tray_windows.py`)
- "AdvAttendance" icon next to the clock when the hub runs
- self-drawn menu (shell-theme-proof, the AdvPrint v2.6.2 paint):
  Open Console / Restart hub / Start at logon (checkmark) / Exit
- double-click opens THE ONE UI console
- 100% fail-safe: any error just means no icon, attendance keeps running

**NEW: auto-run at logon - visible and one-click** 
- a NORMAL Startup-app shortcut ("AdvAttendance" in shell:startup),
  NOT a hidden scheduled task - Task Manager > Startup apps can
  enable/disable it with one click
- toggle from: tray menu, console Settings "Hub & auto-run" card,
  `tool.py autorun on|off`, `advattendance.py autorun on`,
  `POST /api/autostart {"enabled":true}` - all flip the same shortcut
- Linux: XDG autostart entry (`~/.config/autostart/advattendance.desktop`)

**NEW: one-click Windows setup** (`install/install-windows.bat`)
- removes Mark-of-the-Web blocks, stops any old hub on port 9236,
  resolves pythonw (bundled runtime first), registers the Startup app,
  creates a Start Menu shortcut, starts the hub hidden, health-checks it
- `UNINSTALL-WINDOWS.bat` + `hub-stop.ps1` (bullet-proof stop: service,
  port PIDs, renamed images) for clean removal
- `START-ADVATTENDANCE.vbs` / `START-CONSOLE.vbs` silent starters

**NEW: controller CLI** (`tool/tool.py`)
- no args = opens the console with token auto-login
- start / stop / restart / status / doctor / dashboard /
  autorun on|off / service-install | service-remove | service-status /
  uninstall / version

**NEW: restart hub** - clean self-relaunch from the tray menu, the
console Settings tab (`POST /api/restart`) or tool.py; a failed launch
never takes the running hub down

**NEW: token auto-login** - the console boots logged in when opened via
tray/window/tool.py (`?token=` exchanged once for an admin session via
the loopback-only `POST /api/session-exchange`)

**NEW: optional headless Windows service** (`tool/service_main.py`)
- services.msc shows "AdvAttendance Hub Service"; auto-restart on crash
- install from the Settings tab or `advattendance.py service-install`
  (UAC once); headless mode has no tray by design - if BOTH the Startup
  app and the service run, the second one exits gracefully

**NEW: hub control REST API** - GET/POST `/api/autostart`,
POST `/api/restart`, GET `/api/service`, POST `/api/service/install`,
POST `/api/service/remove` (admin role); `/health` now reports
autostart + service + port

**FIXED: gui_app.py hub-path bug** - v1 pointed at the project root
instead of the tool folder, so the window could never auto-start the
hub and users saw a dead page ("the tool does not work"). Also added:
token auto-login, keep-alive in browser fallback, wider browser search.

**IMPROVED: doctor** - reports auto-run state, service state, tray and
gui module presence; serve prints the auto-run state at boot; a
second-instance start now prints a friendly "already running" message
instead of a traceback.

**Console** - Settings tab gains the "Hub & auto-run" card (auto-run
switch, Restart hub, service install/remove + state); version strings
read 2.0.0.


## v1.0.0 - 2026-12-27 (first release)

The Python edition. Built on the AdvPrint-Pro hub pattern:
one single-file zero-dependency hub + ONE console UI + build.cmd.

**Windows build fix (re-issue, same version)**
- The build's doctor self-check kept its SQLite connection (WAL mode)
  open while trying to delete `dist\doctor-tmp` - Windows cannot delete
  a folder holding an open database file, so build.cmd died at step 4/6.
- Fix: `DB.close()` added (WAL checkpoint + close); the doctor scratch
  folder now lives in the SYSTEM temp directory, not in `dist\`; the
  scratch wipe is best-effort and can never fail the build; `wipe()` is
  hardened (6 retries, read-only-bit clearing, `attrib` + `rmdir /s /q`
  fallback on Windows).

**Architecture**
- `tool/advattendance.py` - THE hub: pure Python 3.8+ standard library,
  zero pip dependencies, SQLite storage, config.json + token security
- `tool/console.html` - THE ONE UI: AdvPrint-style theme system
  (Navy / Emerald / Midnight), sidebar tabs, per-panel Docs buttons,
  built-in Guide with screenshots
- `tool/gui_app.py` - native window ladder (pywebview -> Qt -> GTK ->
  Chrome --app -> browser)
- `build.cmd` + `scripts/build-all.py` - one-click Windows build;
  byte-compiles everything, runs the doctor, packages dist/ zips

**Attendance core**
- Multi-device ZKTeco: pull (TCP 4370, pyzk wire protocol), push
  (ADMS /iclock/cdata, auto-registration) and built-in simulators
- Biometric identifiers per user: fingerprint / face / RFID card / QR-PIN
- Categories: Student / Teacher / Staff / Visitor + custom
- Attendance engine: shifts with grace + half-day rules, holidays
  (recurring), weekend days, late / early-out / absent auto-computed
- Reports: daily summary, month calendar matrix (P/L/H/A/V/W),
  range statistics, CSV export everywhere

**Connect ANY software (brand-free)**
- REST: POST /api/punch accepts generic JSON, school-ERP style
  (User_id/Time/Status) and batch payloads - any system can connect
- Pull: /api/logs, /api/report/*, CSV export
- Webhooks out with HMAC-SHA256 signatures
- API keys with scopes; IP lockout; audit log

**Roles**
- admin / operator / viewer with scrypt-hashed passwords
