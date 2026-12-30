# AdvAttend + Advanced School - full step-by-step guide

> **Deep dive:** `docs/ADVANCED-SCHOOL-INTEGRATION.md` is the complete
> user + technical process for the Advanced School Management
> CodeIgniter source (endpoint `/biometric`, payload spec, the exact
> lookup SQL, `student_attendences` vs `staff_attendance` tables,
> curl tests and troubleshooting).

**Students AND staff (teachers, other users) attendance at the same
time** - one AdvAttend hub, the same devices, routed per group to your
Advanced School Management software (and anything else).

```
   gate / classroom devices (any ZKTeco)
                 |
            AdvAttend hub            one hub, one database
        groups: Student / Teacher / Staff ...
                 |
     +-----------+---------------------------+
     |                                       |
  STUDENT punches                         STAFF punches
  day-wise first punch                   every punch (IN + OUT)
  admission numbers (ext codes)          employee numbers (ext codes)
     |                                       |
  Advanced School                        Advanced School (staff
  (student attendance)                    module) / HR / payroll
```

Every step below names the exact console screen. Total time: about
30 minutes for a small school.

---

## Step 0 - Run AdvAttend

- **Windows:** double-click `AdvAttend-Setup-2.3.4.exe` (or `run_hub.bat`
  for portable). The console opens at `http://127.0.0.1:9236/ui`.
- **Linux / macOS:** `sh install/install-unix.sh`.
- First login: **admin / admin123** (change it in Settings right away).

The hub is your middleware: devices talk to it, it stores every punch
in SQLite and relays to your software - offline-safe with retry.

## Step 1 - Create your groups (Student, Teacher, Staff)

Console → **Personnel → Organization** (Groups &amp; organization).

- The default groups **Student, Teacher, Staff, Visitor** are already
  there - rename or add your own (e.g. "Class 6", "Support Staff").
- Every person belongs to exactly one group. This one field is what
  the whole student/staff split keys off: reports, relay routing and
  exports all read it.

## Step 2 - Add your people (students + staff together)

Console → **Personnel → Employee / Users**.

1. **One by one:** Add user → fill User ID (device PIN), Full name,
   Group (Student / Teacher / Staff), Sub-group (e.g. class or dept).
2. **In bulk:** Users → Import CSV (columns `user_id,name,category,
   department` - the group name goes in `category`).
3. The **device User ID can be ANY number** - you do NOT need it to
   equal the admission number. That link is made in Step 4.

Enroll the same User ID on each device (fingerprint / card / face),
or use Device Control → Sync users to push the hub's list to the
devices.

## Step 3 - Add your devices

Console → **Device → Device Control** → Add device.

- **Pull mode (recommended in-school):** AdvAttend reads punches from
  the device every few seconds. Set IP + port 4370.
- **Push mode (ADMS):** on the device, set the server address shown in
  Connect → Connection details; the device sends punches itself.
- **Mixed:** any device can have both modes at once.
- Simulator devices (demo) can stay enabled or off - they only add
  demo punches.

## Step 4 - External codes + group alignment (once, not per person)

Students and staff keep **any** User ID on the devices. Two things
replace the old per-person mapping:

1. **External code on each user** - Console -> Personnel -> Employee.
   Fill **External code** (the admission no for students, employee no
   for staff) plus **Class** and **Section**. In bulk: Users ->
   Import CSV with a column `ext_code` (admission_no / employee_no
   also accepted). The users table shows the Ext code column.
   The code can be ANY format - UUIDv7 (`018f3e2a-7c1b-...`) from modern
   sites or plain bigint ids from older ones; AdvAttend treats both as
   plain text, so mixed systems work at the same time.
2. **Group alignment per destination** - done once in Step 5 / 6:
   for each group you set the model name your software expects and
   the code column it uses. There is no per-person mapping screen at all.

## Step 5 - Connect Advanced School (student attendance)

Console → **Connect → Software connectors → Advanced School → Use
preset**, then in **Settings → Website relay** (or do it as a relay
target below):

| Setting | Value |
|---|---|
| Website punch receiver URL | your Advanced School attendance endpoint (the URL their old tool called `SiteURL`) |
| Payload format | **Advanced School** (`{uid, user_id, t, ip, serial_number}`) |
| Send which punches | **First punch per person per day** (day-wise) |
| Group alignment (Student row) | type `student`, column `admission_no`, code from **External code** |
| Only send these groups | **Student** |
| Enable relay | on → Save → **Test now** |

On the Advanced School side (same settings their old tool needed):

1. Advanced School **v5.2.0+** on your server.
2. *System Settings → General Setting*:
   - Attendance Type: **Day Wise**
   - **Biometric Enable**: checked
   - **Device Serial Numbers**: your devices' serials, comma-separated.
3. Students appear with their admission numbers (Step 4's external
   codes, sent as `{code}`).

## Step 6 - Staff attendance at the SAME time

Teachers and other staff keep full IN/OUT history for payroll. Console
→ **Connect → Software connectors → Add / edit a destination**:

| Setting | Value |
|---|---|
| Name | `Staff attendance` |
| Punch receiver URL | your staff endpoint (Advanced School staff module, HR, payroll...) |
| Payload format | **Custom template** |
| Custom template | `{"{code_column}":"{code}","type":"{type}","name":"{name}","timestamp":"{ts}","direction":"{punch}"}` |
| Send which punches | **Every punch** |
| Group alignment (Teacher + Staff rows) | type `teacher` / `staff`, column `employee_no`, code from **External code** |
| Only send these groups | **Teacher + Staff** (check both) |
| Enabled | on → Save destination → Test |

Now the SAME gate device serves both flows: a student's punch goes
to the student endpoint (day-wise, admission no) and a teacher's punch
goes to the staff endpoint (every punch, employee no) - at the same
time, automatically, because routing is by group.

**Need the old tool's exact format for staff too?** Just make a
second destination with Payload format = Advanced School and
groups = Teacher + Staff.

## Step 7 - Reports for both worlds

Everything works per group, for every person:

- **Students:** Report → Summary Reports / month calendar matrix
  (present / late / absent / holiday per day, Excel export); Absent
  list for guardian SMS.
- **Staff:** Late-in / Early-out, Overtime, daily summary for payroll;
  Attendance Log with filters (group, device, date).
- The Transaction Report and every CSV export carry the group column,
  so school-side and payroll-side views stay separate.

## Step 8 - Daily operation &amp; maintenance

- **Outbox (Settings tab):** punches wait here if your server is down
  and retry automatically (30s → 1h backoff). Buttons: Flush now /
  Retry failed.
- **Connect → Sync log:** every in/out transfer with status codes -
  the first place to look if Advanced School missed a punch.
- **Settings → Data &amp; backup:** Download backup (CSV set) - do it
  weekly.
- **Full backups (v2.3.6):** Settings → Data & backup - turn on
  Auto-backup (interval + keep count) or press **Backup now**; a .zip of
  the whole database + config.json is kept in the data folder's
  `backups\` directory. Download any backup from the list.
- **Demo data:** the first real import or users sync removes the demo
  devices + simulator automatically (Settings has a manual button too).
- **About → Run doctor:** self-check of data folder, database,
  console, port and devices.
- **Audit log:** who changed what (mappings, relay config, manual
  punches) - useful for disputes.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Advanced School shows nothing | Connect → Sync log: red rows? Check URL/token; Test now; check device serials in Advanced School settings |
| Wrong code sent | Personnel → Employee: the person's External code; then the destination's group alignment (model / column / code from) |
| Students arriving on the staff endpoint | Destination's group checkboxes - uncheck what shouldn't be there |
| Punch lost while site down | Nothing to do - the Outbox delivers it when the site returns (see Settings → Outbox) |
| Two people ended up with same code | Impossible by design - the console rejects it with a 409 conflict message |

## Cheat sheet - what lives where

| Thing | Console place |
|---|---|
| Groups (Student / Teacher / Staff) | Personnel → Organization |
| People (students + staff) | Personnel → Employee / Users |
| External codes (admission / employee no) | Personnel → Employee (+ CSV import/export) |
| Model alignment (per destination) | The destination editor (Connect) or Settings → Website relay |
| Advanced School connection | Settings → Website relay or Connect → Software connectors |
| Student vs staff routing | group checkboxes on each destination |
| Offline queue | Settings → Outbox |
| Transfer history | Connect → Sync log |
| REST API for your own software | Connect → Ready-made templates (API keys) |

---

*AdvAttend v2.3.4 - MIT licensed, Bit Dream IT. Payload reference:
`docs/CONNECT-SOFTWARE.md`, API reference: `docs/API.md`.*
