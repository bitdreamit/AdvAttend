# AdvAttendance API - connect ANY software

AdvAttendance is brand-free: your school ERP, HR system, payroll, access
control or a 5-line script - anything that can send HTTP can integrate.
Every endpoint below works with an **API key** (Console > Connect Any
Software > Create key) unless marked *console*.

**Base URL:** `http://127.0.0.1:9236` (LAN: `http://<pc-ip>:9236`)
**Auth headers:** `X-API-Key: advatt_...` (machine) or
`X-Auth: <session>` (console).

---

## Push punches (we receive)

### POST /api/punch
One punch per call. Accepts several payload styles - pick the one your
software speaks:

```json
// generic JSON
{"user_id": "1001", "ts": "2026-01-15 08:32:00", "punch": 0, "device": "Main Gate IN"}

// school-ERP style (mapped automatically)
{"User_id": "1001", "Time": "2026-01-15 08:32:00", "Status": 0}

// ISO timestamp also fine
{"user_id": "1001", "timestamp": "2026-01-15T08:32:00"}
```
- `punch`: `0` = IN, `1` = OUT. Unknown direction codes map to `0`.
- unknown `device` names are accepted and stored with the punch.
- Response: `{"ok": true, "accepted": 1, "total": 1, "records": [...]}`

### POST /api/punch/batch
```json
{"records": [{"user_id": "1001", "ts": "...", "punch": 0},
             {"user_id": "1002", "ts": "...", "punch": 1}]}
```
Up to 5000 records per call. Response reports `accepted` / `total`.

### POST /iclock/cdata?SN=<serial>   *(device push protocol)*
ZKTeco devices configured with an ADMS server URL push here
(`PIN=...\tTime=...\tStatus=...` line format). Devices auto-register on
first contact with status `online`. Console users see them under Device
Control.

---

## Pull data (we serve)

| Endpoint | Description |
|---|---|
| `GET /health` | public: app, version, uptime, devices online |
| `GET /api/logs?from=YYYY-MM-DD&to=YYYY-MM-DD&user_id=&device=&limit=` | raw punches |
| `GET /api/report/daily?day=YYYY-MM-DD` | per-person status (present/late/half-day/absent...) |
| `GET /api/report/range?from=&to=` | per-day aggregates |
| `GET /api/report/month?year=&month=` | calendar matrix rows (P/L/H/A/V/W) |
| `GET /api/export/attendance?from=&to=` | CSV download |
| `GET /api/export/persons` | CSV download |
| `GET /api/persons?q=&category=` | user directory |
| `GET /api/devices` | device list + status |
| `GET /api/dashboard` | today counters, feed, week trend |

Write scope vs read scope: keys created with `read,write` can push; keys
with `read` cannot. Admin-only endpoints (api keys, webhooks, audit) are
never reachable with an API key.

---

## Webhooks (we push to you)

Register a URL in Console > Connect Any Software > Webhooks. On every new
punch AdvAttendance POSTs:

```json
{"event": "punch", "at": "2026-01-15 08:32:01",
 "records": [{"user_id": "1001", "ts": "2026-01-15 08:32:00",
              "punch": 0, "device_id": 1, "source": "device"}]}
```

**Signature:** `X-AdvAttendance-Signature: sha256=<hex>` where
`<hex> = HMAC-SHA256(secret, raw_body)`. The signing secret is shown in
Console > Settings (`webhook_secret`); per-webhook secrets override it.
Verify before trusting the payload:

```python
import hmac, hashlib
sig = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
assert hmac.compare_digest("sha256=" + sig, request.headers["X-AdvAttendance-Signature"])
```

Send a test volley any time: **Send test** button (fires a payload to all
enabled webhooks).

---

## Console-only endpoints (session auth, for the built-in UI)

`/api/login`, `/api/logout`, `/api/whoami`, `/api/bootstrap`,
`/api/persons/save`, `/api/persons/delete`, `/api/categories/save`,
`/api/devices/save`, `/api/devices/delete`, `/api/devices/action`,
`/api/shifts/save|delete`, `/api/shift-assign`, `/api/holidays/save|delete`,
`/api/settings/save`, `/api/apikeys/*`, `/api/webhooks/*`,
`/api/import/csv`, `/api/users/save`, `/api/audit`, `/api/sync-log`,
`/api/logs-hub`, `/api/doctor`, `/api/auth-users`.

Roles: **admin** (everything), **operator** (people, devices, shifts,
reports), **viewer** (read-only).

---

## Quick recipes

**Python (your ERP pushes one punch):**
```python
import urllib.request, json
req = urllib.request.Request(
    "http://127.0.0.1:9236/api/punch",
    data=json.dumps({"User_id": "1001", "Time": "2026-01-15 08:32:00"}).encode(),
    headers={"X-API-Key": "advatt_...", "Content-Type": "application/json"})
print(urllib.request.urlopen(req).read().decode())
```

**PHP (pull today's report):**
```php
$ctx = stream_context_create(["http" => ["header" => "X-API-Key: advatt_..."]]);
$report = json_decode(file_get_contents(
    "http://127.0.0.1:9236/api/report/daily?day=2026-01-15", false, $ctx), true);
```

**Node.js (webhook receiver):**
```js
// verify the HMAC, then handle req.body.records
```

---

## Sync log

Console > Connect Any Software > Sync log shows every in/out transfer with
status codes - the first place to look when an integration misbehaves.


---

## Hub control endpoints (v2.0.0, session auth - ADMIN role)

Machine-level control, same ones the tray menu and the Settings tab use.

### GET /api/autostart
```json
{"enabled": true, "path": "C:\\Users\\me\\AppData\\...\\Startup\\AdvAttendance.lnk",
 "supported": true}
```

### POST /api/autostart
Body: `{"enabled": true|false}` - toggles the Startup-app shortcut.
```json
{"ok": true, "enabled": true, "path": "..."}
```

### POST /api/restart
Clean self-relaunch of the hub (settings/DB kept).
```json
{"ok": true, "message": "hub restarting - the page reconnects automatically in a few seconds"}
```

### GET /api/service
```json
{"service": {"installed": false, "running": false, "state": "not installed"}}
```

### POST /api/service/install   /   POST /api/service/remove
Windows only - triggers the UAC prompt on the hub machine, then installs
/removes the "AdvAttendance Hub Service" (sc.exe). Responds immediately;
check `GET /api/service` a few seconds later.

### POST /api/session-exchange   (loopback 127.0.0.1 ONLY)
Body: `{"token": "<bootstrap token from config.json>"}` - used by the tray,
gui_app and tool.py to open the console already logged in:
```json
{"ok": true, "token": "<session token>", "role": "admin", "username": "admin"}
```
