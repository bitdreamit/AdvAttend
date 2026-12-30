# AdvAttend + Advanced School Management — full integration process

*(Updated for the current smart-academy source: the hardened
`/biometric` endpoint with the optional `biometric_key` site key,
staff in/out times and `biometric_min_gap`.)*

**User guide AND technical guide** for connecting AdvAttend to the
Advanced School Management software (the CodeIgniter source at
`github.com/SirajCse/smart-academy`), with **students and staff in
different tables of one management system** — each group keeping its
own category / class / department handling.

```
 gate / classroom devices (any ZKTeco, any PIN)
        |
   AdvAttend hub  (groups: Student / Teacher / Staff ...)
        |   one relay destination, Advanced School format
        |   Student  -> {code} = admission_no
        |   Teacher  -> {code} = employee_id
        |   Staff    -> {code} = employee_id
        v
 POST https://your-school/biometric      (the site's own endpoint)
        |
        |- student match  -> student_attendences table  (in + out times)
        |- staff match     -> staff_attendance table     (one row / day)
```

- **Part 1** — User process (school admin, no coding)
- **Part 2** — Technical process (for the CodeIgniter developer)
- **Part 3** — Customisations + troubleshooting

---

# PART 1 — USER PROCESS (step by step)

Total time ≈ 30–45 minutes. Nothing on the site needs code changes —
the site already has the `/biometric` endpoint built in.

## Step 1 — Install AdvAttend

- **Windows:** double-click `AdvAttend-Setup-2.3.8.exe` (or `run_hub.bat`
  portable). Console: `http://127.0.0.1:9236/ui`, login `admin / admin123`.
- **Linux:** `sudo dpkg -i AdvAttend-v2.3.8.deb && advattend setup`.
- Change the admin password (Settings → Console accounts).

## Step 2 — Prepare the school site (Advanced School side)

In Advanced School Management, as the admin:

1. **System Settings → General Setting**
   - **Biometric:** enable (tick).
   - **Biometric Device:** the **serial numbers** of your devices,
     comma-separated — exactly the serials shown in AdvAttend
     (Device → Device Control → the SN column). Punches from serials
     not in this list are rejected (403 Device not registered).
2. **Site key (recommended)** — in the site's
   `application/config/config.php` set:
   ```php
   $config['biometric_key'] = 'advatt_9c4f30a5ce62a69a02ee3ab2485e714daf630d28';
   ```
   Now the endpoint only accepts punches that carry this key. In
   AdvAttend, put the **same value in the destination's Site key /
   token field** — AdvAttend sends it automatically as `?key=...`
   (you can also paste it straight into the URL:
   `https://school/biometric?key=advatt_9c4f...`).
   **Each school gets its own key**: one AdvAttend destination per
   school (its own URL + its own key), or one hub per tenant data
   folder. Leave the config empty to disable the check (not
   recommended for internet-facing sites).
3. **Students must exist and be active in the CURRENT session**
   (Front Desk → student list). The site matches by
   **admission number**.
4. **Staff/teachers must exist** (Human Resource → staff list). The
   site matches by **employee ID**.
5. **Attendance schedule** (per class-section, and for staff):
   System Settings → attendance schedule / time ranges must be
   configured, otherwise punches arrive but are marked
   "Attendance setting not configured" (see troubleshooting T3).

> The admission numbers and employee IDs must not collide (they are
> matched in one lookup). Most schools already keep them distinct —
> e.g. admission numbers like `2026-0417` and employee IDs like
> `EMP-101`.

## Step 3 — Create your groups in AdvAttend

Console → **Personnel → Organization**. The defaults
**Student / Teacher / Staff / Visitor** are ready; add your own
(e.g. "Class teacher"). Every person belongs to exactly one group —
this is what routes and aligns everything downstream.

## Step 4 — Add your people (both worlds at once)

Console → **Personnel → Employee → Add user** (or **Import CSV** for
hundreds):

| Person | Group | Device User ID (any!) | **External code** |
|---|---|---|---|
| Rahim (student, Class 6-A) | Student | `1001` | `2026-0417` (his admission no) |
| Nusrat (teacher, Math) | Teacher | `1002` | `EMP-101` (her employee ID) |
| Jamil (office staff) | Staff | `1003` | `EMP-114` |

The **External code** is the ONLY link to the site — the device PIN can
be any number. CSV columns: `user_id,name,category,ext_code,class,section`
and group paths like `Student / Class 6-A` split automatically.

**Tip (bulk from the site itself):** if you can export the site's
student list to CSV (admission_no + name + class), import it here and
map `admission_no` → External code in Excel — one paste.

## Step 5 — Enroll users on the devices

Enroll each person's fingerprint / card / face with the device
**User ID = the AdvAttend PIN** (`1001`...). Or push the whole user
list from AdvAttend (Device Control → sync users). The site never
sees the PIN — it receives the External code from Step 6.

## Step 6 — Connect the site (one relay destination)

Console → **Connect → Software connectors → Add / edit a destination**:

| Setting | Value |
|---|---|
| Name | `Advanced School` |
| Punch receiver URL | `https://your-school.example.com/biometric` (see T1 if the URL differs) |
| Site key / token | the school's `$config['biometric_key']` — sent automatically as `?key=...` |
| **Payload format** | **Advanced School** (`{uid, user_id, t, ip, serial_number}`) |
| **Send which punches** | **Every punch** (students get in + out times; staff keeps 1 row/day) |
| **Group alignment — Student row** | type `student`, column `admission_no`, code from **External code** |
| **Group alignment — Teacher row** | type `staff`, column `employee_id`, code from **External code** |
| **Group alignment — Staff row** | type `staff`, column `employee_id`, code from **External code** |
| Only send these groups | leave ALL unchecked (everyone) |
| Enabled | ✔ → **Save destination** → **Test** |

Why one destination for both worlds: the site's `/biometric` endpoint
looks the person up once — `admission_no` for students, `employee_id`
for staff — and writes to the matching table. AdvAttend's group
alignment supplies the right code per group, so one URL feeds both
tables of the same management system.

(The primary relay in Settings → Website relay works too — same fields.)

## Step 7 — Verify end-to-end

1. In AdvAttend press **Test** on the destination (connectivity + format).
2. Punch a student card at the gate → AdvAttend **Live punch feed**
   shows the punch; Connect → **Sync log** shows a green `200` row.
3. In the site: Front Desk → student attendance for today — the
   student is marked present with the punch time.
4. Punch a teacher → HR → staff attendance shows the day marked.

## Step 8 — Daily operation

- **Live gate screen** (dashboard): different sounds for check-in
  (one high beep) and check-out (two low beeps) + optional spoken
  announce.
- **Outbox** (Settings): if the site is down, punches queue and
  retry automatically — nothing is lost.
- **Backups:** Settings → Data & backup → Auto-backup ON (a full
  database + config zip, scheduled).
- Reports for both worlds: students (month matrix, absent list) and
  staff (late-in / early-out, overtime) — all per group.

---

# PART 2 — TECHNICAL PROCESS (CodeIgniter developer)

What actually happens inside the site, so you can debug or customise.

## 2.1 The endpoint

`application/controllers/Biometric.php` → `index()` — a plain POST
receiver (no session/auth needed). URL: `/biometric`
(`https://site/biometric` or `https://site/index.php/biometric`
without URL rewriting).

## 2.2 The payload AdvAttend sends

One JSON object per punch (the site stores the raw body in
`biometric_device_data`, extra fields are harmless):

```json
{"uid": "2026-0417", "user_id": "2026-0417", "t": "2026-12-30 08:32:00",
 "ip": "192.168.1.201", "serial_number": "CJ7X204860001"}
```

- `user_id` = AdvAttend's `{code}` for that person — for the Student
  group it is the **admission_no**, for Teacher/Staff the
  **employee_id** (group alignment), each person's external code.
- `t` = punch timestamp `YYYY-MM-DD HH:MM:SS`.
- `serial_number` = the device serial (from AdvAttend's device table).
- **`user_id` charset:** letters, digits, space, dot, underscore, dash
  and slash, max 60 chars — so admission numbers, employee IDs,
  UUIDv7 ids and bigints all pass (a colon or other symbol is
  rejected with 400).
- The key: `?key=<biometric_key>` on the URL (AdvAttend appends the
  destination's token automatically for the Advanced School format).

## 2.3 Device + person lookup (site code)

```php
// Biometric.php (site)
if ($settings->biometric) {                              // biometric enabled
  $devices = array_map('trim', explode(",", $settings->biometric_device));
  if (in_array($params['serial_number'], $devices)) {    // serial registered
    $record = $this->student_model->biometric_attendance($params['user_id']);
```

```sql
-- Student_model::biometric_attendance() — ONE union lookup
SELECT staff.id, staff.employee_id, ..., 'staff' AS table_type
  FROM staff WHERE employee_id = '<user_id>'
UNION
SELECT student_session.id, students.admission_no, ..., 'student' AS table_type
  FROM students
  JOIN student_session ON student_session.student_id = students.id
  ...
  WHERE student_session.session_id = <current_session>
    AND users.role = 'student' AND students.is_active = 'yes'
    AND students.admission_no = '<user_id>'
```

**The two-tables-in-one-management split happens right here:**
`table_type` decides the insert target.

## 2.4 Where the rows land

**Student punch → `student_attendences`** (via
`Stuattendence_model::onlineattendence`):

- 1st punch of the day: INSERT with `in_time` = punch time;
  `attendence_type_id` computed from the class-section's
  attendance-schedule time ranges; fires the
  `student_present_attendence` mail/SMS hook.
- 2nd punch of the day: UPDATE sets `out_time` (+ recomputed type).
- 3rd+ punches: ignored ("already submitted").
- Columns: `student_session_id, date, attendence_type_id,
  biometric_attendence=1, remark, created_at, biometric_device_data,
  in_time, out_time`.

So **students need BOTH punches** → keep AdvAttend's
*Send = Every punch* for the student flow (NOT first-daily).

**Staff punch → `staff_attendance`** (via
`Staffattendancemodel::onlineattendence`):

- 1st punch of the day: INSERT (`staff_id, date,
  staff_attendance_type_id, biometric_attendence=1, remark,
  created_at, biometric_device_data`).
- Any further punch that day: ignored (one row per staff per day —
  no in/out times by default; customisation 3.1 adds them).

## 2.5 Response codes

| HTTP | Message | Meaning |
|---|---|---|
| 200 | `Attendance submitted` | row written (or in/out time set) |
| 200 | `Attendance already submitted` | duplicate punch for the day (both times set) |
| 400 | `Bad request.` | not POST |
| 400 | `Missing field: ...` | user_id / t / serial_number absent |
| 400 | `Invalid user_id` / `Invalid time` | charset or timestamp rejected |
| 401 | `Invalid key` | `?key=` missing or wrong — check the destination's Site key |
| 403 | `Biometric is disabled` | enable Biometric in the site's settings |
| 403 | `Device not registered: <sn>` | add the device serial to the site's Biometric Device list |
| 404 | `No student or staff found for: <id>` | nobody matched — check the person's External code vs admission_no / employee_id |
| 422 | `Attendance setting not configured...` | attendance schedule ranges missing for that class-section / staff — see T3 |

Any non-2xx keeps the punch in AdvAttend's outbox (retried with
backoff), so nothing is silently lost.

AdvAttend logs every exchange in **Connect → Sync log** with the
status code and stores failures in the outbox for retry.

## 2.6 Test the endpoint directly (no device needed)

```bash
curl -X POST "https://your-school/biometric?key=advatt_9c4f30a5ce62a69a02ee3ab2485e714daf630d28" \
  -H "Content-Type: application/json" \
  -d '{"uid":"2026-0417","user_id":"2026-0417",
       "t":"2026-12-30 08:32:00","ip":"192.168.1.201",
       "serial_number":"CJ7X204860001"}'
```

Expect `Attendance submitted`, then run it again — the second call
sets the student's `out_time`.

## 2.7 Multi-tenant / multiple projects

- **One hub per tenant data folder:** `ADVATT_DATA=C:\AdvAttend\tenant1`
  (each hub = own DB, devices, relays, backups, port via config).
- **Codes are plain text** — a project using UUIDv7 ids and another
  using bigint ids can both feed AdvAttend as External codes at the
  same time; smart-academy matches `admission_no` / `employee_id`
  strings either way.

---

# PART 3 — Customisations (optional code for the site)

### 3.1 Staff in/out times — built in (config only)

The current source already keeps staff in_time/out_time in
`staff_attendance` (no code change needed). Two config keys control it,
in `application/config/config.php`:

```php
// minimum seconds between punches before out_time is set (default 600)
$config['biometric_min_gap'] = 600;
// id of the "Present" type in the staff_attendance_type table (default 1)
$config['biometric_staff_present_type'] = 1;
```

The same `biometric_min_gap` also protects the student flow: a second
punch within the gap does not overwrite the out_time.

### 3.2 Skip staff punches per device (gate-only students)

If a device should only ever send students: in AdvAttend → the
destination's **Only send these groups** = Student. Staff punches from
that device still land in AdvAttend reports but are not relayed.

### 3.3 Different sites for students and staff

Two destinations, each with its own URL + group filter:
- `Student attendance` → `https://site-a/biometric`, groups = [Student]
- `Staff attendance`    → `https://site-b/biometric`, groups = [Teacher, Staff]

## Troubleshooting

| # | Symptom | Fix |
|---|---|---|
| T1 | 404 on /biometric | the site needs URL rewriting; try `/index.php/biometric`, or set `$config['index_page']` appropriately |
| T2 | 401 Invalid key | the destination's Site key ≠ the site's `$config['biometric_key']` — copy it exactly (or clear both) |
| T3 | "Attendance setting not configured" (422) | create the class-section attendance schedule time ranges (and staff schedule) in the site's settings |
| T4 | Student marked but no out time | ensure AdvAttend sends **every punch** (not first-daily) and the second punch is past `biometric_min_gap` |
| T5 | 404 No student or staff found | the person's **External code** doesn't match the site's admission_no / employee_id — fix it in Personnel, or the namespaces collided (make them distinct) |
| T6 | 403 Device not registered | add the device's serial to the site's Biometric Device list (comma-separated) |
| T7 | Site down at punch time | nothing to do: the AdvAttend outbox retries with backoff until it returns |

---

*AdvAttend v2.3.8 — MIT licensed, Bit Dream IT. Related:
`docs/ADVANCED-SCHOOL-GUIDE.md` (console walk-through),
`docs/CONNECT-SOFTWARE.md` (any software), `docs/API.md` (REST API).*
