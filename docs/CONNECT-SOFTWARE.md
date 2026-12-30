# AdvAttend → connect ANY software (any brand: school, HR, hospital, ERP)

AdvAttend is the middleware between your biometric devices and your
software - **any brand, any vertical**. The RIGHT side of that chain is
fully configurable, so AdvAttend can replace brand-specific tools (for
example the old *Smart School Biometric Attendance App* - now rebranded
**Advanced School**) and feed **any**
system that speaks JSON - at the same time, to several systems at once.

```
ZKTeco devices ──► AdvAttend hub ──► Advanced School (or any school brand)
                               ├──► HR / payroll system
                               ├──► hospital / clinic software
                               └──► any REST API (webhook, pull, API key)
```

---

## 1. Replace the old tool - connect Advanced School (5 minutes)

The Smart School Biometric Attendance App (now **Advanced School**) is
a small pyzk wrapper that
watches ONE device and POSTs every first punch of the day to your Smart
School URL as:

```json
{"uid": "<user_id>", "user_id": "<user_id>", "t": "YYYY-MM-DD HH:MM:SS",
 "ip": "<device ip>", "serial_number": "<device serial>"}
```

AdvAttend produces **exactly this payload** with its built-in
**Advanced School format** - no license server, no internet dependency,
works with every device mode (pull, push, simulator, mixed), and never
loses a punch when the site is down (offline outbox with retry).

### On the Advanced School side (same as before)

1. Advanced School **v5.2.0+** (or Smart School v5.2.0+) on your server.
2. *System Settings → General Setting*:
   - **Attendance Type:** `Day Wise`
   - **Biometric Enable:** checked
   - **Device Serial Numbers:** the serial number(s) of your devices,
     comma-separated.
3. Student **Admission Numbers**: either enroll students on the device
   with User ID = admission number (the old way), or - recommended -
   keep **any** User ID on the device and map admission numbers in
   AdvAttend (next section).

### On the AdvAttend side

1. Open the console → **Connect** tab → *Software connectors* →
   click **Use preset** (Advanced School).
   You land on Settings → *Website relay* with
   **Payload format = Advanced School** and
   **Send = first punch per person per day** pre-filled.
2. **Website punch receiver URL**: your Advanced School URL - the same
   value you used as `SiteURL` in the old tool's `settings.py`
   (the Advanced School attendance endpoint that accepts the JSON above).
3. Optionally set a **Token** (Advanced School ignores unknown headers,
   so this is safe) and press **Test now**.
4. Check **Enable relay** → **Save**. Punch a card and watch the
   *Outbox* table: the row turns `sent`.

**What you gain over the old tool:** multi-device support, push/pull
modes, offline retry with backoff, no license server to phone home,
full local reporting, and every punch still in your own database.

---

## 1b. Model alignment - one map per group, not per person

The old tool forced **device User ID = Admission Number**. AdvAttend
decouples the two - without making you map people one by one:

- Keep **any** User ID (PIN) on the devices.
- Each user carries an **External code** field (admission no, employee
  no, patient no...) plus **Class** and **Section** - Personnel -> Employee,
  or one column in the users CSV import/export. No separate mapping
  table to maintain.
- Each relay destination holds a **group alignment** (schema-level):

| Setting | Meaning | Example |
|---|---|---|
| Model / type value | what your software calls that group | `patient`, `doctor`, `student` |
| Unique-code column name | the site's code column for that model | `patient_id`, `admission_no` |
| Code from | Device PIN or the person's External code | `ext` |

- **One template serves every model** - put `{code_column}` in a KEY:

```json
{"{code_column}": "{code}", "type": "{type}", "name": "{name}", "ts": "{ts}"}
```

A Patient punch arrives as `{"patient_id": "P001", "type": "patient",
...}`; a Doctor as `{"doctor_code": "D017", "type": "doctor", ...}` -
same destination, same template, different models. People without an
external code simply send their PIN - a punch is never lost - and the
device PIN always travels as `{pin}`.

So one site with **Patient / Doctor / Referrer / Contract / Staff**
models in a single attendance table works out of the box: every group
is a row in the alignment map, and the payload columns follow it.

---

## 2. Connect HR / hospital / any other software

### A. Presets (Connect tab → Software connectors)

- **HR / payroll** - a custom template such as
  `{"employee_id":"{user_id}","name":"{name}","timestamp":"{ts}",
    "direction":"{punch}","device":"{device}"}`
- **Hospital / clinic** - separate date + time fields:
  `{"staff_code":"{user_id}","date":"{date}","time":"{time}",
    "ward":"{device}","terminal_ip":"{device_ip}"}`

### B. Custom field template (any JSON shape)

Pick **Payload format = Custom template** and write a JSON object whose
**values** can contain placeholders. One POST is sent per punch:

| Placeholder    | Example value          |
|----------------|------------------------|
| `{user_id}`    | `1001` (device PIN / admission no. / employee code) |
| `{pin}`        | `1001` (the original device User ID, even when a mapped code is sent as `user_id`) |
| `{name}`       | `Rahim Uddin` (person name, blank if unknown) |
| `{ts}`         | `2026-01-15 08:32:00`  |
| `{date}`       | `2026-01-15`           |
| `{time}`       | `08:32:00`             |
| `{punch}`      | `0` = IN, `1` = OUT    |
| `{status}`      | device status byte     |
| `{device}`     | device name, e.g. `Main Gate IN` |
| `{device_ip}`  | `192.168.1.201`        |
| `{device_sn}`  | `CJ7X204860001`        |
| `{source}`     | `device` / `api` / `manual` |

Your endpoint just answers **HTTP 200**; anything else (or a timeout)
puts the punch back in the outbox and retries with backoff
(30 s → 1 m → 2 m ... capped at 1 h, up to 10 tries).

### C. Several systems at once (relay targets)

The form in **Settings → Website relay** is your *primary* destination.
Need more? **Connect → Software connectors → Add / edit a destination** -
each extra target has its own URL, token, headers, payload format and
dedup mode. Every punch goes to **all** enabled destinations, each with
its own independent retry queue (Outbox "To" column shows which).

### D. Day-wise mode (first punch per day)

Some school software (Advanced School included) is **day-wise**: it only
wants the FIRST punch of each person each day. Set
**Send = first punch per person per day** and later punches are not
even queued for that destination - exactly like the original tool.

---

## 3. The other three ways software can reach AdvAttend

| Method | Direction | Use case |
|---|---|---|
| **Relay** (this page) | hub → your software | you control nothing; AdvAttend pushes |
| **REST pull** | your software → hub | your software asks for new punches on its own schedule |
| **Webhooks** | hub → your software | signed push (HMAC `X-AdvAttend-Signature`) for a few consumers |
| **API keys** | either | scoped `read` / `read,write` machine access |

- REST pull: `GET /api/logs?from=2026-01-15&to=2026-01-15` with an
  `X-API-Key` header (create keys in Connect → API keys).
- Push in: `POST /api/punch` accepts `user_id`, `ts`, `punch`,
  `device` - field names `User_id` / `Time` / `Status` / `pin` /
  `timestamp` also work, so most existing tools need zero changes.
- Full API reference: **docs/API.md**.

## 3b. IDs: UUIDv7, bigint - and multi-tenant

- **External codes are plain text**, so a site whose models use
  UUIDv7 ids (`018f3e2a-...`) and a site using bigint ids (`10000042`)
  both work at the same time - as the person's External code, in the
  `{code}` placeholder, everywhere. No conversion, no length limits
  beyond 60 chars per code.
- **Multi-tenant:** one AdvAttend hub per tenant data folder
  (`ADVATT_DATA=C:\AdvAttend\tenant1` etc. - or one install per
  tenant). Each hub is fully isolated: its own database, config,
  devices, relays and backups. Single-tenant is just the default
  folder. Group alignment is per destination, so one hub can also
  serve one site with many models at once.

## 4. Field-name mapping cheat sheet

AdvAttend's inbound `/api/punch` already speaks several dialects:

| AdvAttend | also accepted |
|---|---|
| `user_id` | `User_id`, `pin` |
| `ts`      | `Time`, `time`, `timestamp` (ISO `T` also fine) |
| `punch`   | `Status`, `Punch` |
| `device`  | `serial`, `SN` (device name or serial number) |

For outbound, the custom template maps anything to anything - so a
system that wants `{"card":"{user_id}"}` is a one-line template.

---

*AdvAttend v2.3.2 - MIT licensed, Bit Dream IT.*
