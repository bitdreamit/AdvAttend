# AdvAttend API - connect ANY software

AdvAttend is brand-free: your school ERP, HR system, payroll, access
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
punch AdvAttend POSTs:

```json
{"event": "punch", "at": "2026-01-15 08:32:01",
 "records": [{"user_id": "1001", "ts": "2026-01-15 08:32:00",
              "punch": 0, "device_id": 1, "source": "device"}]}
```

**Signature:** `X-AdvAttend-Signature: sha256=<hex>` where
`<hex> = HMAC-SHA256(secret, raw_body)`. The signing secret is shown in
Console > Settings (`webhook_secret`); per-webhook secrets override it.
Verify before trusting the payload:

```python
import hmac, hashlib
sig = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
assert hmac.compare_digest("sha256=" + sig, request.headers["X-AdvAttend-Signature"])
```

Send a test volley any time: **Send test** button (fires a payload to all
enabled webhooks).

---

## Website relay - outbound formats + destinations (v2.3.2)

The relay pushes every punch to your software. Configure it in Console >
Settings > Website relay (primary) and Console > Connect Any Software >
Software connectors (extra destinations). Payload formats:

- `advattend` - batch envelope, one POST per flush:
  ```json
  {"app": "AdvAttend", "at": "2026-01-15 08:32:01",
   "records": [{"user_id": "1001", "ts": "2026-01-15 08:32:00",
                "punch": 0, "device": "Main Gate IN", "device_ip": "192.168.1.201",
                "device_sn": "CJ7X204860001", "source": "device"}]}
  ```
- `advanced-school` - one POST **per punch**, exactly what the
  Advanced School tool sends (label shown as "Advanced School"):
  ```json
  {"uid": "1001", "user_id": "1001", "t": "2026-01-15 08:32:00",
   "ip": "192.168.1.201", "serial_number": "CJ7X204860001"}
  ```
- `custom` - one POST per punch built from a JSON template you write;
  placeholders: `{user_id} {name} {ts} {date} {time} {punch} {status}
  {device} {device_ip} {device_sn} {source} {pin}`.

Dedup mode per destination: `all` (every punch) or `first-daily`
(first punch per person per day - Advanced School day-wise
attendance).

Groups per destination (`groups`): JSON array of group ids - only
people in those groups are sent (empty = everyone - students and
staff together). Students -> one endpoint, teachers + staff -> another,
from the same devices.

Person ID per destination (`id_source`): `pin` (device User ID as
enrolled - default) or `link:<kind>` (the person's mapped external
code of that kind, e.g. `link:admission`). Unmapped people fall back
to their PIN; the original PIN is always available as `{pin}`.

Headers sent: `Content-Type: application/json` plus your token in both
`X-AdvAttend-Token` and `Authorization: Bearer`, plus any extra headers
you configure. Non-2xx or timeout re-queues the punch with backoff
(30s, 1m, 2m ... 1h cap, 10 tries).

### Relay config endpoints (session auth, ADMIN)
- `POST /api/website/save` - keys `website_enabled, website_url,
  website_token, website_headers, website_users_url,
  website_new_user_url, website_interval, website_batch,
  website_format (advattend|advanced-school|custom),
  website_custom_fields, website_dedup (all|first-daily),
  website_id_source (pin|link:<kind>)`
- `POST /api/website/test` - sends a test payload **in the configured
  format**
- `POST /api/relays/save` - create/update an extra destination
  (`name, url, token, headers, format, custom_fields, dedup, enabled,
  id_source, groups, id` for update)
- `POST /api/relays/delete` - `{"id": N}` (also drops its pending rows)
- `POST /api/relays/test` - `{"id": N}` test ping in the target's format
- `POST /api/outbox/flush` - flush the primary relay AND all targets
- `GET /api/outbox?n=50` - queue rows with a `dest` label per destination

### ID mapping endpoints (device user <-> your software's code)
- `GET /api/links?kind=` - list mappings
  `{"links":[{id, person_row, user_id, name, kind, ext_id, updated}],
    "kinds":["admission", ...]}` (operator+)
- `POST /api/links/save` - `{"user_id", "kind", "ext_id", "id"?}` upsert;
  409 + a clear message when the code is already mapped to another
  person (admin)
- `POST /api/links/delete` - `{"id": N}` (admin)
- `POST /api/links/import` - `{"csv": "user_id,kind,ext_id\n..."}` bulk
  upsert, conflicts skipped and counted (admin)
- `GET /api/links/export?kind=` - CSV download (operator+)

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
{"enabled": true, "path": "C:\\Users\\me\\AppData\\...\\Startup\\AdvAttend.lnk",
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
/removes the "AdvAttend Hub Service" (sc.exe). Responds immediately;
check `GET /api/service` a few seconds later.

### POST /api/session-exchange   (loopback 127.0.0.1 ONLY)
Body: `{"token": "<bootstrap token from config.json>"}` - used by the tray,
gui_app and tool.py to open the console already logged in:
```json
{"ok": true, "token": "<session token>", "role": "admin", "username": "admin"}
```
