# AdvAttend + Advanced School Management — the full integration process

*(Complete merged guide, AdvAttend v2.3.8 + the current smart-academy
source — verified against the live code and the real settings screens.)*

**One document for the whole project**: prepare the school site → set
up AdvAttend → test with a card → go live. The user part needs no
coding; the technical reference at the end explains every moving part
for the CodeIgniter developer.

Worked example: *Greenland Public School and College*
(test copy `http://bsckn.dd/`, live `https://www.glpsc.edu.bd/`).
Everything applies to any smart-academy installation.

```
 gate / classroom devices (any ZKTeco, any PIN)
        |
   AdvAttend hub  (groups: Student / Teacher / Staff ...)
        |   one relay destination, Advanced School format
        |   Student  -> {code} = admission_no
        |   Teacher  -> {code} = employee_id
        |   Staff    -> {code} = employee_id
        |   + ?key=<site key>  (per school)
        v
 POST https://your-school/biometric
        |
        |- student match  -> student_attendences (in_time + out_time)
        |- staff match    -> staff_attendance    (in_time + out_time)
```

- **Part 1** — Prepare the school site (school admin / one-time)
- **Part 2** — Set up AdvAttend
- **Part 3** — Test and go live
- **Part 4** — Technical reference (developer)
- **Part 5** — More than one school (multi-tenant / different keys)

> Do the whole process on a **test copy** of the site first (e.g.
> `http://bsckn.dd/`), and only then repeat on the live site.

---

# PART 1 — PREPARE THE SCHOOL SITE

## Step 1 — Back up, then update the site files

Back up the database and every file you are about to replace.

If the site source is **not** a fresh clone/pull of
`github.com/SirajCse/smart-academy`, copy these files from the
biometric package into the site (the GitHub repo already has them):

| File | Copy to |
|---|---|
| `Biometric.php` (includes the `/biometric/users` auto-sync endpoint) | `application/controllers/` |
| `Staffattendance.php` | `application/controllers/admin/` |
| `Student_model.php` | `application/models/` |
| `Stuattendence_model.php` | `application/models/` |
| `Staffattendancemodel.php` | `application/models/` |
| `staffattendancelist.php` | `application/views/admin/staffattendance/` |

## Step 2 — Edit `application/config/config.php`

Generate one key **per school**:

```bash
php -r "echo 'advatt_'.bin2hex(random_bytes(20)), PHP_EOL;"
```

Add to config.php:

```php
// punches must carry this as ?key=... or the site answers 401
$config['biometric_key']     = 'PASTE_YOUR_KEY_HERE';

// seconds between punches before a second punch counts as "out" (default 600)
$config['biometric_min_gap'] = 600;

// id of "Present" in the staff_attendance_type table (default 1)
$config['biometric_staff_present_type'] = 1;
```

If `csrf_protection` is `TRUE`, add the endpoint to the existing list:

```php
$config['csrf_exclude_uris'] = 'biometric';
```

> Without this the POST is rejected (403) before it ever reaches the
> biometric code. Leave `biometric_key` empty only on a closed LAN
> test site — never on an internet-facing school site.

Keep the key out of documents and Git.

## Step 3 — Turn the settings on (the real screens)

All of this is on one page:
**System Settings → General Setting → Attendance Type** tab
(`…/schsettings/attendancetype`).

1. **QR Code / Barcode / Biometric Attendance → Enabled** (top radio).
   Turning this on also reveals the class-time section below.
2. **Devices (Separate By Comma)** — paste the device serial numbers,
   comma-separated, exactly as shown in AdvAttend
   (Device → Device Control → SN column). Punches from any other
   serial are rejected with 403.
3. **Class Attendance Time For Auto Attendance Submission
   (Day Wise With Cron Setting)** — one time per class-section
   (Play, Nursery, One … Eight, A/B section). Fill the first row and
   press **Copy First Detail For All** if all classes share one time.
4. Switch to the **Student** tab → **Student Attendance Setting** —
   for every class-section set the ranges:
   **Present (P) / Late (L) / Half Day (F)** —
   *Entry From* / *Entry Upto* (hh:mm:ss) / *Total Hour*.
   > A student's **first** punch outside every range is rejected
   > (422) — the ranges must cover all realistic arrival times.
5. Switch to the **Staff** tab → **Staff Attendance Setting** — the
   same ranges per **role**: Admin, Teacher, Accountant, Librarian,
   Receptionist, Super Admin —
   Present (P) / Late (L) / Half Day (F) / Half Day Second Shift (SH).
   > A staff punch outside every range is simply marked **Present**
   > (configurable via `biometric_staff_present_type`).
6. Optional: **Low Attendance Limit** (%) for low-attendance reports.
7. **Save.**

## Step 4 — Check the people data

1. **Students** (Front Desk → student list): active, enrolled in the
   **current session**, each with a unique **admission number**.
2. **Staff/teachers** (Human Resource → staff list): active, each with
   an **employee ID** and a role (Teacher / Accountant / …).
3. **No admission number may equal an employee ID.** The lookup
   matches staff first, so a collision would send a student's punch to
   the staff table. E.g. admission `2026-0417` vs employee `EMP-101`.

---

# PART 2 — SET UP ADVATTEND

## Step 5 — Install and log in

- **Windows:** run `AdvAttend-Setup-v2.3.8.exe` (or `run_hub.bat`
  portable). **Linux:** `sudo dpkg -i AdvAttend-v2.3.8.deb &&
  advattend setup`.
- Open `http://127.0.0.1:9236/ui`, log in `admin / admin123`
  and change the password **at once**
  (Settings → Console accounts).

## Step 6 — Add the devices

**Device → Device Control → Add device** — pull mode (device IP,
port 4370) or push mode (ADMS). Each device serial must match the
site's **Devices (Separate By Comma)** list from Step 3. Punches from
an unlisted serial are rejected by the site (403).

## Step 7 — Add people (both worlds at once, role-wise)

**Personnel → Organization** first: the groups must mirror the site's
own structure, because that is what routes, reports and aligns
everything downstream. Since v2.3.9 AdvAttend ships them ready:

- **Student** (+ class / section sub-paths, e.g. `Student / Class 6-A`)
- **One group per staff ROLE** — exactly the roles of the site's
  **Staff Attendance Setting** screen: **Teacher, Accountant,
  Librarian, Receptionist, Admin, Super Admin** (+ a generic
  **Staff** for any other role, + **Visitor**)

> **Why role-wise?** The site applies its staff attendance ranges
> **by each person's own role** (it knows the role from the staff
> table), so nothing about the role needs to be sent — the punch only
> carries the employee ID. Role-wise groups in AdvAttend are for
> **your** side: route only teachers to a staff site, run per-role
> reports (late Teacher vs late Receptionist), and keep one alignment
> row per role group. Existing hubs get the role groups added once
> automatically (v2.3.9); a deleted group is never re-added.

Then **Personnel → Employee → Add user** (or **Import CSV** for
hundreds). Every person belongs to exactly one group:

| Person | Group | Device User ID (any!) | **External code** |
|---|---|---|---|
| Rahim (student, Class 6-A) | Student | `1001` | `2026-0417` (admission no) |
| Nusrat (teacher, Math) | Teacher | `1002` | `EMP-101` (employee ID) |
| Selina (accountant) | Accountant | `1004` | `EMP-105` |
| Rashed (librarian) | Librarian | `1005` | `EMP-108` |
| Jamil (office staff) | Staff | `1003` | `EMP-114` |

The **External code is the only link to the site** — the device PIN
can be any number. CSV columns:
`user_id,name,category,ext_code,class,section` with group paths like
`Student / Class 6-A` or `Teacher / Math` (split automatically,
departments auto-created).

> **Fill the External code for everyone.** If blank, the device User
> ID is sent — which may match the wrong person on the site.
>
> Bulk tip: export the site's student list to CSV
> (admission_no + name + class) and import it — one paste.

## Step 8 — Enroll on the devices

Enroll fingerprint / card / face with **device User ID = the AdvAttend
PIN** (`1001`…), or push the whole list from AdvAttend
(Device Control → sync users). The site never sees the PIN.

## Step 9 — Connect the site (one relay destination)

**Connect → Software connectors → Add / edit a destination**:

| Setting | Value |
|---|---|
| Name | `Advanced School` |
| Punch receiver URL | `https://your-school.example.com/biometric` (use the **final** URL — a redirect loses the punch) |
| Site key / token | the school's `$config['biometric_key']` — sent automatically as `?key=...` |
| **Payload format** | **Advanced School** (`{uid, user_id, t, ip, serial_number}`) |
| Send which punches | **Every punch** (students need in + out times) |
| Group alignment — Student row | type `student`, column `admission_no`, code from **External code** |
| Group alignment — every staff-role row (Teacher, Accountant, Librarian, Receptionist, Admin, Super Admin, Staff) | type `staff`, column `employee_id`, code from **External code** — one row per role group, all identical |
| Only send these groups | all unchecked (everyone) |
| Enabled | ✔ → **Save destination** |

> Do **not** also point **Settings → Website relay** at the same URL —
> every punch would be sent twice. (Using the primary relay instead of
> a destination also works — same fields — just never both.)

## Step 9b — Auto user sync (site → AdvAttend, students AND staff)

The site can push its whole user list to AdvAttend on a schedule, so
people never have to be typed twice. The site side ships as
`docs/site/Biometric.php` (the same controller as the punches, with an
added `users()` method — URL `GET /biometric/users`, protected by the
same key).

In AdvAttend → **Settings → Website relay**:

| Setting | Value |
|---|---|
| Users list URL (GET) | `https://your-school.example.com/biometric/users` |
| Users pull interval | e.g. `60` minutes (or press **Pull users now** once) |
| Site key / token | the same `$config['biometric_key']` — sent as `X-AdvAttend-Token` and `?key=` |

What one pull does (v2.3.13+):

- **Staff** arrive role-wise: each staff member's AdvAttend group
  becomes their site role (Teacher, Accountant, Librarian,
  Receptionist, Admin, Super Admin), with the department as sub-group
  and the **employee ID as External code**.
- **Students** arrive in the **Student** group with their
  **class + section** and the **admission number as External code**
  (current session, active students only).
- Missing groups auto-create; nothing is deleted.
- **No duplicates:** an existing person is matched by **External
  code** — so the people you imported from CSV (device PIN as user_id,
  employee ID as External code) are UPDATED in place, not duplicated.
  The device PIN user_id stays untouched.
- Test it directly: `curl "https://your-school/biometric/users?key=YOUR_KEY"`
  must return the JSON array (students + staff).

> The pull only ever creates/updates people in AdvAttend — punches
> and the device enrollment stay as they are. New students appear in
> the next pull; leaving students are simply not re-sent by the site
> (AdvAttend keeps the old person — deactivate it manually if
> needed).

## Step 10 — Press Test

**Test** sends a sample payload. The sample has no real person code,
so an error reply is **normal** — read the code:

| Result | Meaning |
|---|---|
| HTTP 400 | **Good.** URL and key accepted (it reached the field check) |
| HTTP 401 | Site key ≠ the site's `biometric_key` — copy it exactly |
| HTTP 404 | Wrong URL — try `/index.php/biometric` (URL rewriting off) |
| HTTP 403 | CSRF protection is on — add the `csrf_exclude_uris` line (Step 2) |
| Connection refused / timeout | wrong server, firewall or port |

---

# PART 3 — TEST AND GO LIVE

## Step 11 — Test with curl (test copy only)

This writes real attendance — use a **test student**. Change the
admission number, serial, date and times to suit your data:

```bash
# arrival
curl -i -X POST "https://your-school/biometric?key=PASTE_YOUR_KEY_HERE" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"2026-0417","t":"2026-12-30 08:32:00",
       "serial_number":"YOUR_SERIAL"}'

# exit (more than 10 minutes later)
curl -i -X POST "https://your-school/biometric?key=PASTE_YOUR_KEY_HERE" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"2026-0417","t":"2026-12-30 14:00:00",
       "serial_number":"YOUR_SERIAL"}'
```

Expect `Attendance submitted` twice; the site shows in time and out
time. (The key belongs **in the URL** as `?key=` — that is what the
endpoint validates; AdvAttend appends it the same way automatically.)

## Step 12 — Test with real cards

- [ ] Student punches: in time + status appear
- [ ] Same student within ~1 minute: nothing changes (`min_gap`)
- [ ] Same student after 10+ minutes: **out time** appears
- [ ] Staff punches on time: Present with in time
- [ ] Staff punches outside ranges: still Present, in time recorded
- [ ] **Connect → Sync log** shows code 200 rows

## Step 13 — Daily use

- **Site down?** Punches wait in the **Outbox** and retry
  automatically: 30s → 1m → 2m → 4m → … capped at 1h.
  After **10 failed tries (≈ 3 hours)** a punch is marked *failed* —
  fix the cause, then press **Retry failed**. Nothing is lost.
- **Save the manual staff page only after people arrive** — saving
  early marks everyone without a punch as absent and sends absent
  SMS. A later punch corrects the status.
- On biometric days, do not use "Set attendance for all" before people
  arrive — schedule times would be saved as arrival times.
- Turn on **Settings → Data & backup → Auto-backup**.
- **Live gate screen** (dashboard): one clean beep on every punch
  (check-in and check-out alike) + optional name announce.
- Reports for both worlds: students (month matrix, absent list) and
  staff (late-in / early-out, overtime) — all per group.

---

# PART 4 — TECHNICAL REFERENCE (developer)

## 4.1 The endpoint

`application/controllers/Biometric.php` → `index()` — a plain POST
receiver, no session/auth. URL `/biometric` (or
`/index.php/biometric` without URL rewriting). Validations in order:
method → **key** → fields → charset → timestamp → site biometric
enabled → serial registered → person found → attendance stored.

## 4.2 The payload AdvAttend sends

One JSON object per punch (raw body also stored by the site in
`biometric_device_data`):

```json
{"uid": "2026-0417", "user_id": "2026-0417", "t": "2026-12-30 08:32:00",
 "ip": "192.168.1.201", "serial_number": "CJ7X204860001"}
```

- `user_id` = the person's `{code}` — admission_no (Student group) or
  employee_id (Teacher/Staff) via group alignment.
- `user_id` charset: `^[A-Za-z0-9 ._/\-]{1,60}$` — admission numbers,
  employee IDs, UUIDv7 and bigint ids all pass; quotes/backslashes are
  rejected (400) to guard the lookup.
- `t` = `YYYY-MM-DD HH:MM:SS`; the site uses this time, not the
  arrival time at the server.
- Auth: `?key=<biometric_key>` on the URL — AdvAttend appends the
  destination's token automatically for the Advanced School format
  (never duplicated if you already pasted it into the URL). The token
  also travels as `X-AdvAttend-Token` / `Bearer` headers for other
  receiver styles, but this endpoint reads the URL key.

## 4.3 Person lookup — one UNION, two tables

```sql
SELECT staff.id, staff.employee_id, …, 'staff' AS table_type
  FROM staff WHERE employee_id = '<user_id>'        -- staff matched first
UNION
SELECT student_session.id, students.admission_no, …, 'student' AS table_type
  FROM students
  JOIN student_session ON …
  WHERE student_session.session_id = <current_session>
    AND users.role = 'student' AND students.is_active = 'yes'
    AND students.admission_no = '<user_id>'
```

`table_type` decides the insert target — this is how **students and
staff in different tables of one management** share one endpoint.

## 4.4 Where the rows land

**Student → `student_attendences`** (`Stuattendence_model::onlineattendence`):
- 1st punch: INSERT `in_time` + `attendence_type_id` from the
  class-section range (P/L/F); fires the present mail/SMS hook.
- Later punches: `in_time` = earliest, `out_time` = latest when
  ≥ `biometric_min_gap` apart; the type is recomputed from the entry
  range and the **total hours** (`Total Hour` column of the setting).
- A punch that changes nothing answers "already submitted" (200).

**Staff → `staff_attendance`** (`Staffattendancemodel::onlineattendence`):
- 1st punch: INSERT with `in_time`; the type is
  `biometric_staff_present_type` (default Present).
- Later punches: same in/out logic with the min gap.
- The staff view (`staffattendancelist.php`) shows and edits
  in/out times; a blank box never wipes a biometric time.

## 4.5 Response codes

| HTTP | Message | Meaning |
|---|---|---|
| 200 | `Attendance submitted` | row written (in and/or out time set) |
| 200 | `Attendance already submitted` | punch changed nothing |
| 400 | `Bad request.` | not POST |
| 400 | `No Parameter Found` / `Missing field: …` | body not JSON / field absent |
| 400 | `Invalid user_id` / `Invalid time` | charset or timestamp rejected |
| 401 | `Invalid key` | `?key=` missing or wrong |
| 403 | `Biometric is disabled` | enable in General Setting |
| 403 | `Device not registered: <sn>` | serial not in the Devices list |
| 404 | `No student or staff found for: <id>` | External code ≠ admission_no / employee_id |
| 422 | `Attendance setting not configured…` | no time range covers the punch (students) |

Any non-2xx keeps the punch in AdvAttend's outbox and retries with
backoff (30s → 1h, 10 tries ≈ 3h). Every exchange appears in
**Connect → Sync log** with the status code — and the keyed URL.

## 4.6 Config keys on the site

| Key | Default | Effect |
|---|---|---|
| `biometric_key` | *(empty)* | empty = key check off; set = `?key=` required |
| `biometric_min_gap` | 600 | seconds between in and out (students + staff) |
| `biometric_staff_present_type` | 1 | staff type when outside every range |
| `csrf_protection` / `csrf_exclude_uris` | — | must exclude `biometric` when CSRF is on |

---

# PART 5 — MORE THAN ONE SCHOOL

Each school's endpoint checks only **its own** key, so:

- **One hub, many destinations (same organisation):** one destination
  per school — its own URL, its own Site key, its own group filter +
  alignment. `?key=` is appended per destination, so different keys
  for different schools at the same time is the normal case.
  Caveat: destinations filter by **group**, not by device — if two
  schools' people share the same groups (both have "Student"), keep
  them on separate hubs.
- **Split students and staff across sites (role-wise):** two
  destinations with **Only send these groups**:
  - `Student attendance` → `https://site-a/biometric`,
    groups = **[Student]**
  - `Staff attendance` → `https://site-b/biometric`,
    groups = **[Teacher, Accountant, Librarian, Receptionist, Admin,
    Super Admin, Staff]** — every staff-role group, so a new role
    group never silently drops punches
- **Full tenant isolation (recommended):** one hub per school, each
  with its own data folder, DB, devices, relays and backups:
  `ADVATT_DATA=C:\AdvAttend\school1` (Windows) or
  `ADVATT_DATA=/var/lib/advattend/school1` (Linux), its own port via
  config. Codes are plain text, so one school can use UUIDv7 ids and
  another bigint ids at the same time — both just become External
  codes.

## Troubleshooting

The Sync log shows the code; the curl command from Step 11 shows the
exact message.

| # | Symptom | Fix |
|---|---|---|
| T1 | 404 on /biometric | URL rewriting off — try `/index.php/biometric` |
| T2 | 401 Invalid key | destination's Site key ≠ the site's `biometric_key` — copy exactly (or clear both) |
| T3 | 403 with CSRF on | add `'biometric'` to `csrf_exclude_uris` (Step 2) |
| T4 | 422 Attendance setting not configured | widen the class-section P/L/F ranges to cover all arrival times |
| T5 | Student marked but no out time | send **every punch** (not first-daily); second punch must be past `biometric_min_gap` |
| T6 | 404 No student or staff found | person's External code ≠ admission_no / employee_id; or the namespaces collided (make them distinct) |
| T7 | 403 Device not registered | add the serial to General Setting → Devices (comma-separated) |
| T8 | Site down at punch time | nothing to do — the outbox retries with backoff |
| T9 | Wrong person on the site | blank External code sent the device PIN — fill the External code |
| T10 | "People" count in the Attendance Log is higher than the Users list (e.g. 37 vs 20) | punches for IDs that no longer have a person — stale demo/test people (v2.3.11+ removes demo people on first import) or deleted users. Their punches can never match on the site: **Attendance Log → search the ID → Del** (one by one or as a filtered batch), then check the count again |
| T11 | Punches in the log but nothing in the site's tables | the relay is not sending: check **Enable relay** is on (or the destination is enabled), the destination points at the site's real URL (not the placeholder), the group alignment rows exist (Teacher/…/Librarian → `staff` / `employee_id` / External code — re-enter them if you set them before v2.3.10, they did not save), and the site's **Devices** list contains every device serial that relays (punches from an unlisted serial get 403). Watch Connect → Sync log for the codes |

---

*AdvAttend v2.3.8 — MIT licensed, Bit Dream IT. Related:
`docs/ADVANCED-SCHOOL-GUIDE.md` (console walk-through),
`docs/CONNECT-SOFTWARE.md` (any software), `docs/API.md` (REST API).*
