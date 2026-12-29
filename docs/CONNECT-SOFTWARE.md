# AdvAttend → connect ANY software (any brand: school, HR, hospital, ERP)

AdvAttend is the middleware between your biometric devices and your
software - **any brand, any vertical**. The RIGHT side of that chain is
fully configurable, so AdvAttend can replace brand-specific tools (for
example the old *Advanced School Biometric Attendance App* - now rebranded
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

The Advanced School Biometric Attendance App (now **Advanced School**) is
a small pyzk wrapper that
watches ONE device and POSTs every first punch of the day to your Advanced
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

1. Advanced School **v5.2.0+** (or Advanced School v5.2.0+) on your server.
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

## 1b. ID mapping - User / Student / Staff codes (no re-enrolling)

The old tool forced **device User ID = Admission Number** - meaning
re-enrolling everyone when IDs didn't match. AdvAttend decouples them:

- Keep **any** User ID (PIN) on the devices.
- In **Connect → ID mapping**, map each person to the code your
  software expects. The **kind** is a free label you choose:
  `admission`, `student`, `employee`, `staff`, `roll`, or whatever
  your software calls it.
- Each relay destination has a **"Person ID to send"** setting:
  - `Device User ID (PIN)` - as enrolled (default, zero change)
  - `Mapped code: admission` (etc.) - send that person's mapped code
- **No conflicts are possible:** one code can never belong to two
  people (database-UNIQUE per kind, with a clear error message).
  People without a mapping simply send their PIN - a punch is never
  lost - and the original PIN always travels along as `{pin}`.
- **Bulk:** CSV import (`user_id,kind,ext_id`) and CSV export - a
  school with 500 students maps in one paste. Export first, edit in
  Excel, import back.

So the same punch can carry the **admission number** to the school
app, the **employee number** to payroll and the **staff code** to the
hospital system - all at once, from the same devices, no conflicts.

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
