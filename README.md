# AdvAttendance v2.0.0

**Biometric attendance hub for ANY software** - multi-device ZKTeco management,
fingerprint / face / RFID card / QR identifiers, shifts, holidays, reports,
and a brand-free REST API that any school ERP, HR system or payroll can
connect to.

Built on the **AdvPrint-Pro hub pattern** - and v2.0.0 completes it with the
FULL controller layer AdvPrint Pro has (menu / settings / auto-run / easy setup):

| | |
|---|---|
| `tool/advattendance.py` | THE hub - single file, **zero pip dependencies** (pure Python 3.8+ stdlib), SQLite storage |
| `tool/console.html` | THE ONE UI - AdvPrint-style themes (Navy / Emerald / Midnight), sidebar tabs, built-in Guide with screenshots |
| `tool/gui_app.py` | Native window ladder: pywebview -> Qt -> GTK -> Chrome `--app` -> browser. v2: hub-path bug FIXED + token auto-login |
| `tool/tray_windows.py` | **NEW** - Windows tray icon with a self-drawn menu: Open Console / Restart hub / Start at logon / Exit |
| `tool/tool.py` | **NEW** - controller CLI: start / stop / restart / status / doctor / dashboard / autorun on-off / service / uninstall |
| `tool/service_main.py` | **NEW** - optional headless Windows service (services.msc: "AdvAttendance Hub Service") |
| `install/install-windows.bat` | **NEW** - ONE-CLICK setup: unblock, stop old hub, auto-run registration, silent start, health check |
| `install/UNINSTALL-WINDOWS.bat` | **NEW** - clean removal (auto-run + service + shortcuts, keeps your data) |
| `install/START-*.vbs` | **NEW** - silent starters (hidden hub / console window) |
| `build.cmd` | One-click Windows build (Python only - **no pip, no Node.js, no DB server**) |
| `run_hub.bat` | Double-click starter (errors stay visible) |

## Quick start (the easy way - Windows, FULL zip = NO Python needed)

**Use the FULL zip** (`AdvAttendance-v2.0.0-portable.zip`): it bundles the
official Python 3.11 embeddable runtime in `installer\runtime\` (incl.
`AdvAttendance.exe`), so the target PC needs NO Python install - just unzip
and double-click. (AdvPrint-Pro ships its runtime the same way.)

```text
1. Unzip AdvAttendance-v2.0.0-portable.zip anywhere
2. Double-click install\install-windows.bat     <- one click, no questions
   (NO Python install needed - the bundled runtime runs the hub)
2. Double-click install\install-windows.bat     <- one click, no questions
   - registers AUTO-RUN: Task Manager > Startup apps shows "AdvAttendance"
   - starts the hub hidden + health-checks it
   - puts an AdvAttendance TRAY ICON near the clock (menu: Open Console /
     Restart hub / Start at logon / Exit)
3. The console opens with token AUTO-LOGIN - no password typing.
   (First time login if asked: admin / admin123)
```

Manual way: `run_hub.bat` (hub in a console window) or
`install\START-CONSOLE.vbs` (native window). Console: `http://127.0.0.1:9236/ui`.

First run seeds 3 simulator devices, 12 demo users and one week of punches so
every screen has live data. Switch the simulators off in Settings once your
real devices are in.

## What v2.0.0 adds (the missing premium features)

- **Menu** - Windows tray icon next to the clock, self-drawn menu (same
  shell-theme-proof paint as AdvPrint Pro): Open Console, Restart hub,
  Start at logon (checkmark), Exit. Double-click opens the console.
- **Auto-run, easily** - the same Startup-app shortcut AdvPrint uses:
  visible in Task Manager > Startup apps, one-click enable/disable.
  Toggle it from ANY of: the tray menu, the console Settings tab
  ("Hub & auto-run" card), `python tool/tool.py autorun on|off`,
  `python tool/advattendance.py autorun on`, or the API
  `POST /api/autostart {"enabled":true}`.
- **Settings** - Settings tab now also controls the machine side:
  auto-run switch, Restart hub button, optional Windows service
  install/remove (UAC once), service state.
- **Restart hub** - clean self-relaunch from tray / console / API - no
  more hunting the process in Task Manager.
- **Token auto-login** - the console opens already logged in as admin
  (loopback-only `POST /api/session-exchange`; the bootstrap token never
  leaves the machine).
- **Controller CLI** - `tool/tool.py start | stop | restart | status |
  doctor | dashboard | autorun on|off | service-* | uninstall`.
- **Windows service (optional)** - headless mode for PCs that must
  collect attendance before anyone logs in; install from Settings or
  `python tool/advattendance.py service-install`.
- **Fixed v1.0.0 bug** - `gui_app.py` pointed at the wrong hub path, so
  the window could never auto-start the hub ("the tool does not work").
- **Second-instance guard** - starting the hub twice now prints a
  friendly message instead of a traceback.

## Features (hub engine, unchanged in v2.0.0)

- **Devices** - pull (TCP 4370, pyzk-compatible wire protocol), push
  (ADMS `/iclock/cdata`, auto-registration), simulators; Test / Read logs /
  Sync time / Restart per device card
- **Users** - Student / Teacher / Staff / Visitor + custom categories;
  biometric chips per user (FP / Face / Card / QR-PIN); CSV import/export
- **Attendance engine** - shifts (start, end, grace, half-day rule,
  cross-midnight), holidays (one-off + yearly recurring), weekend days;
  late / early-out / half-day / absent computed automatically
- **Reports** - daily summary with worked + late minutes, month calendar
  matrix (P/L/H/A/V/W), range statistics, CSV export everywhere
- **Connect Any Software** - API keys with scopes, POST `/api/punch`
  (generic JSON, school-ERP `User_id/Time/Status` style, batch), pull
  endpoints, webhooks out signed with HMAC-SHA256, sync log
- **Security** - scrypt logins (admin/operator/viewer), session tokens,
  IP lockout after 8 failures, audit trail, `0600` config
- **Diagnostics** - `python tool/advattendance.py doctor`

## CLI

```text
python tool/advattendance.py serve            start the hub (port 9236)
python tool/advattendance.py serve 9237       custom port
python tool/advattendance.py doctor           full self-check
python tool/advattendance.py status           is the hub running?
python tool/advattendance.py autorun on       start at logon ON / OFF
python tool/advattendance.py service-install  optional Windows service
python tool/advattendance.py reset-admin      reset admin password

python tool/tool.py                           open the console (auto-login)
python tool/tool.py start | stop | restart | status | doctor
python tool/tool.py autorun on | off
```

## Build from source

```text
Double-click build.cmd            (Windows)
python scripts/build-all.py       (any OS)
```

Artifacts in `dist/`: portable zip, source zip, SHA256SUMS.

## Connect any software (30 seconds)

```bash
# 1. create a key in Console > Connect Any Software, then:
curl -X POST http://127.0.0.1:9236/api/punch \
  -H "X-API-Key: YOUR_KEY" -H "Content-Type: application/json" \
  -d '{"user_id":"1001","ts":"2026-01-15 08:32:00","punch":0}'

# school-ERP style payloads work too:
curl -X POST http://127.0.0.1:9236/api/punch \
  -H "X-API-Key: YOUR_KEY" -H "Content-Type: application/json" \
  -d '{"User_id":"1001","Time":"2026-01-15 08:32:00","Status":0}'
```

Full endpoint reference: [docs/API.md](docs/API.md).
Windows build guide: [docs/BUILD-WINDOWS.md](docs/BUILD-WINDOWS.md).

---
by Bit Dream IT - MIT licensed, 100% local, no cloud.
