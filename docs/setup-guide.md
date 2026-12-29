# AdvAttend v2.2.5 — The Complete A–Z Setup Guide

**Install → upgrade → connect devices → connect the API → daily use.**
Written for everyone — no technical knowledge needed. Every step is numbered, nothing left out.
(The illustrated version of this guide with real screenshots is `docs/setup-guide.html` —
all pictures live in `docs/shots/`. Bit Dream IT — Innovative IT Solution, MIT license.)

---

## PART 1 — Before you start

AdvAttend is a **self-hosted attendance hub**. It sits on your own computer, collects every
punch (clock-in / clock-out) from your ZKTeco devices, applies your shift rules, and gives you
reports, approvals and a website relay — with nothing sent to any cloud.

```
ZKTeco devices  ⇄  AdvAttend (this PC)  ⇄  any software (website / ERP / payroll)
```

What you need: your Windows 10/11, macOS or Linux computer, the AdvAttend package, nothing
else — the Windows Setup bundles its own Python runtime. ZKTeco device(s) and a website are
optional. AdvAttend works completely offline.

## PART 2 — Install on Windows

**Way A — Setup EXE (recommended)**
1. Find `AdvAttend-Setup-v2.2.5.exe` in your Downloads folder.
2. Double-click → **Next** → keep the suggested location (`%LocalAppData%\Programs\AdvAttend`)
   → **Install** → **Finish**. If Windows asks “Do you want to allow this app to make changes?”
   click **Yes** — admin rights are used only to close the old AdvAttend safely.
3. The installer stops any old AdvAttend → backs up your data → installs → registers
   auto-start → starts the hub → opens the console.

**Way B — the zip (portable)**
1. Extract the zip anywhere.
2. Open the `install` folder, double-click **`install-windows.bat`**; type **Y** when it asks
   to open the console.
3. Automatic results: Startup app "AdvAttend" (Task Manager → Startup), Start-Menu shortcut,
   tray icon near the clock (double-click = console; right-click = Open / Restart / Exit).

First-time login: **admin / admin123**. If SmartScreen appears: **More info → Run anyway**.

## PART 3 — Upgrade from an older version (v2.2.5 fix)

> **Never uninstall first.** Just run the new Setup over the old version — it stops the old
> one safely (even a copy started “as Administrator”), keeps every employee, punch, report
> and password, and upgrades in place.

1. Run the new Setup EXE (or `install-windows.bat`) directly. Click **Yes** if Windows asks
   for permission.
2. You will see: `[OK] Previous version found … upgrading IN PLACE, all attendance data is KEPT`
   → `[OK] Safety copy of your data saved to C:\Users\you\.advattend\upgrade-backup`
   → `[OK] Previous version stopped - every file is free for the new install` → `[OK] Hub is running`.
3. If a file is somehow still locked, Setup shows a **friendly window with exact instructions**
   (close the tray icon → Exit, or restart the PC) with a Retry button — the old
   “Error opening file for writing … runtime_bz2.pyd” Abort/Retry/Ignore dialog is gone.
4. Open the console — everything is still there.

If something is still locked (rare): close AdvAttend windows/tray and re-run Setup; if it
still fails, restart the PC and run Setup. Uninstalled by mistake? No data loss — install the
new version, it picks up `%USERPROFILE%\.advattend` automatically.

## PART 4 — Install on Linux / macOS

```sh
unzip AdvAttend-2.2.5-source.zip && cd AdvAttend-2.2.5
sh install/install-unix.sh
# Console: http://127.0.0.1:9236/ui  (admin / admin123 first time)
# Data: ~/.advattend   Log: ~/.advattend/hub.log   Stop: pkill -f advattend.py serve
```
Headless server: use systemd with `ExecStart=/usr/bin/python3 /path/tool/unix/hub/advattend.py serve`.

## PART 5 — First login & change the passwords

| Account | Password | May do |
|---|---|---|
| admin | admin123 | everything |
| operator | operator123 | daily work (devices, corrections, reports) |
| viewer | viewer123 | look only |

**Change all three now** — Settings → Console accounts.

## PART 6 — Add your people

1. **Employee → Add employee**: User ID (must match the device, e.g. 1001), name, category,
   department → Save.
2. **Organization**: build the departments tree.
3. Many people? **Employee → Import CSV** with `user_id,name,category,department` rows.

## PART 7 — Devices A–Z

**7a. No hardware yet — simulators (2 minutes).** Settings → Attendance rules →
"Run built-in simulator devices" → Save. Test devices generate punches automatically.

**7b. PULL mode (hub collects from the device)**
1. On the device: `MENU → Comm. → Ethernet` → set IP (e.g. 192.168.1.201), mask
   255.255.255.0, gateway = your router → `ESC`.
2. `ping 192.168.1.201` from the PC must reply.
3. **Device Control → Add device**: Name, Serial number (device sticker / System Info),
   IP, Port **4370**, Comm key **0**, Mode **pull** → Save.
4. Press **Test** → the row turns **online**; punches flow into Transaction Report.

**7c. PUSH mode (ADMS — the device phones home)**
1. On the device: `MENU → Comm. → ADMS/Cloud Server` → Server address = your PC's IPv4
   (`ipconfig`), Server port = **9236** → `ESC` → device shows *connected*.
2. Approve it: sidebar **Workforce → Device approval → Approve**.
3. Enroll users on the device (same User IDs), or send them from Device Command.

| Mode | Who initiates | Device setting | AdvAttend setting |
|---|---|---|---|
| PULL | AdvAttend asks the device | fixed IP, port 4370 | Add device → pull |
| PUSH (ADMS) | the device sends | ADMS server = PC IP, port 9236 | approve in Device approval |

## PART 8 — API connect A–Z

**Incoming — another server sends punches to AdvAttend**

1. **Connect → API keys → Create key** → copy the key (`advatt_…`), shown once.
2. `POST /api/punch` with header `X-API-Key`:

```bash
curl -X POST http://127.0.0.1:9236/api/punch -H "X-API-Key: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"1001","ts":"2026-12-29 08:32:00","punch":0,"device":"Main Gate"}'
```

Field contract: `user_id` (aliases `User_id`, `pin`) · `ts` (`2026-12-29 08:32:00`,
aliases `Time/time/timestamp`) · `punch` 0=IN 1=OUT (aliases `Status/Punch`) ·
`device` name or SN (optional). Batch: wrap up to 5000 in `{"records":[ … ]}`.
Response: `{"ok":true,"accepted":2,"total":2,"records":[…]}`.

Python (no libraries):

```python
import urllib.request, json
req = urllib.request.Request("http://127.0.0.1:9236/api/punch",
    data=json.dumps({"user_id":"1001","ts":"2026-12-29 08:32:00","punch":0}).encode(),
    headers={"X-API-Key":"YOUR_API_KEY","Content-Type":"application/json"}, method="POST")
print(urllib.request.urlopen(req).read().decode())
```

Full API access: `POST /api/login {"username":"admin","password":"…"}` → token →
use header `X-Auth: <token>` on any endpoint (`/api/persons`, `/api/report/daily?day=`,
`/api/report/range?from=&to=`, `/api/export/attendance?from=&to=`, …).

**Outgoing — AdvAttend relays every punch to YOUR website**

1. Your website needs one receiver URL that accepts the punch JSON
   `{ "user_id","name","ts","punch","device" }` and answers HTTP 200.
2. **Connect → Website relay**: receiver URL + secret Token (sent as
   `X-AdvAttend-Token` and `Authorization: Bearer` — verify server-side). Optional
   users-list (GET) and new-user (POST) URLs with interval/batch.
3. Enable → **Test now**. Watch pending/failed/sent + the **Outbox**: punches wait and
   retry with backoff if your site is down — nothing is lost (**Retry failed**, **Flush now**).

Webhooks alternative: Connect → Webhooks → Add (URL + events). Each POST is HMAC-signed
(`X-AdvAttend-Signature: sha256=…`) — verify with your webhook secret.

## PART 9 — Connect from your phone (QR + token pass, new in v2.2.5)

The hub is a small server on your PC. Every phone, tablet or PC on the **same Wi-Fi / office
network** can open the console — and v2.2.5 makes that a one-tap job: the Dashboard shows a
**QR code** and can **pass a token** to your phone, like AdvPrint Pro.

1. Put the phone on the **same Wi-Fi** as the attendance PC (not mobile data).
2. Console → **Dashboard** → card **"Connect from mobile — QR + token pass"**: it shows the
   hub address (e.g. `http://192.168.1.50:9236/ui`) and a QR. Several network cards? Pick the
   right address in the drop-down.
3. Tap **"Pass token to my phone"** → a **6-character pass** appears (e.g. `YBK9KM`) with a
   10-minute countdown, and the QR becomes the **pass QR**.
4. Scan the QR with the phone camera (or open the pair link on the phone) → a small page shows
   the hub + code → one tap on **"Connect to this hub"** → the console opens **already logged
   in as admin**. No password typing.
5. Stay in control: the pass is **single-use**, **expires in 10 minutes**, "**Stop this pass**"
   removes it instantly, and every create/redeem/stop lands in the audit log. Opening a sent
   link only *shows* the page — the code is burned only when somebody taps the connect button.
6. **From any other PC**: type `http://<pc-ip>:9236/ui` and log in — same console, no
   restriction.
7. **Optional restriction**: Settings → **Access from the network** → allowed IPs, comma
   separated (`192.168.1.20, 192.168.1.21`) → Save. Empty = everyone on the network. The PC
   itself (127.0.0.1) is always allowed and the device push (`/iclock`) is never affected.

Phone cannot open the page? Settings → Access from the network → **Copy firewall command** →
run it once in PowerShell *as Administrator* on the attendance PC. Routers with "AP / client
isolation" must have that option off.

| Symptom on the phone | Fix |
|---|---|
| Page does not open / times out | not the same Wi-Fi; firewall command missing; AP isolation on |
| "code expired" on the pair page | passes live 10 minutes — tap "Pass token to my phone" again |
| "your IP is not allowed" | an IP allow-list is set — add the phone IP or clear the field (Settings → Access from the network) |
| QR does not scan | tap "Copy pair link" and send it to the phone instead |

## PART 10 — Daily use

- **Shift & Holiday**: the shift library, per person/group assignment, holidays.
- **Shift planner**: who-works-when for every day (rules Everyone/Category/Department/
  Group/Person — person wins, weekly grid overrides, copy previous week / 4 weeks /
  range, CSV import/export, clash detection). Saved on the server and used by the engine.
- **Approvals**: one-click punch corrections. Workforce menu: roster, overtime, leave,
  correction, late/early rules, comp-off, remote check-in, visitor passes, device approval.
- **Report**: Summary Reports (any range), Late-in/Early-out, Absent, Overtime — CSV export.
- **Live** streams raw traffic; **Workbench** is the daily desk; **Feature catalogue** lists everything.

## PART 11 — Backup, reset password & troubleshooting

- **Your data = one folder**: `%USERPROFILE%\.advattend` (Windows) / `~/.advattend`
  (Linux/macOS): `attendance.db`, `config.json`, logs, automatic `upgrade-backup`.
  Backup = copy the folder (or Settings → Download backup CSV set). Restore = put the
  folder back, start the hub.
- **Forgot admin password?** In the package folder:
  `python tool\windows\hub\advattend.py reset-admin` (Windows) or
  `python3 tool/unix/hub/advattend.py reset-admin` (Linux/macOS) → admin/admin123 again.
  (This is PART 11 — see the troubleshooting table below.)

| Symptom | Fix |
|---|---|
| Console does not open | hub not running — start `run_hub.bat` / `advattend.py serve`; read `.advattend/hub.log` |
| Port 9236 already in use | old instance running — tray Exit, or restart the PC |
| Device offline | ping must reply; IP + port 4370 correct; firewall Allow; same network |
| PUSH device never appears | ADMS IP = PC IPv4 (not 127.0.0.1), port 9236; firewall inbound; approve in Device approval |
| API 401 | add `X-API-Key` header or login token `X-Auth` |
| API 403 write | create a key with scopes read,write |
| Relay failed/pending | receiver must answer 200; then Retry failed / Flush now — nothing lost |
| Install shows “Error opening file for writing … runtime_bz2.pyd” (old versions) | The old AdvAttend is still running. v2.2.5 setups close it automatically; if you still see it: **Abort** → close AdvAttend (tray icon → Exit) or restart the PC → run Setup again. See PART 3 |
| Old version blocks upgrade | v2.2.5 cannot be interrupted — see PART 3; worst case restart PC |

---
*AdvAttend v2.2.5 · © Bit Dream IT — Innovative IT Solution · MIT license ·
Console http://127.0.0.1:9236/ui · Punch API POST /api/punch · Data %USERPROFILE%\.advattend*
