# AdvAttend v2.3.16

World-class attendance MIDDLEWARE:

    multiple devices  <=>  AdvAttend  <=>  your website (http/https
    (ZKTeco pull + push,                         or fully offline - the
    API sources, simulator)                      outbox queues and retries)

Biometric attendance hub (human + AI bot check-in devices) with an
embedded web console, SQLite storage and auto-start. Built on the
**AdvPrint pattern** (extension skipped).

## The tree (AdvPrint pattern)

    tool/windows/hub/    the hub + console + tray (Windows copy)
    tool/unix/hub/       byte-identical copy (synced by the build)
    installer/runtime/   embedded Python 3.11 (Windows) - no install needed
    installer/setup.nsi  NSIS Setup EXE script (the AdvPrint pattern)
    installer/sfx/       official 7-Zip SFX module (no-NSIS fallback)
    install/             install-windows.bat, setup-run.bat,
                         install-unix.sh, START-*.vbs, hub-stop.ps1
    tool/devicesync.py   standalone device bridge (pyzk based, optional)
    scripts/             build-all.py, embed_console.py, smoke_test.py
    docs/                BUILD-WINDOWS.md, API.md, CONNECT-SOFTWARE.md,
                         ADVANCED-SCHOOL-GUIDE.md,
                         ADVANCED-SCHOOL-INTEGRATION.md, user-guide.html

## Use it

**Windows - the easy way:** run `AdvAttend-Setup-2.3.10.exe`
(one file: installs, auto-runs at logon, opens the console - no Python
needed, no admin rights). Undo: `install\UNINSTALL-WINDOWS.bat`.

**Portable:** unzip, double-click `run_hub.bat` (or
`install\install-windows.bat` to register auto-run + Start Menu).

**Linux / macOS:** `sh install/install-unix.sh` (auto-start, health
check) - or on Debian/Ubuntu: `sudo dpkg -i AdvAttend-v2.3.16.deb`
then `advattend setup`.

**Console:** http://127.0.0.1:9236/ui - first login `admin` / `admin123`.
Three themes, Ctrl+K quick search, a Live sync screen (real middleware
events) and - in the Connect tab - the **Website relay** card: set your
website receiver URL + token, tick Enable, and every punch flows to
your site; when the site is down the punches wait in the **Outbox**
(SQLite) and retry automatically.

## New in v2.3.16 - analog clock gate + branding + Android APK

- **Gate screen analog clock:** SVG clock with rim, numbers, minute
  marks and a smooth second hand; built once, punches fade in the
  text; 2s polling; own light/dark faces.
- **Branding:** "AdvAttend by Bit Dream IT - Innovative IT Solutions"
  in the header and the gate screen.
- **Android app:** the same pure-Python hub as an APK
  (tool/android, buildozer) - the phone is the server, console at
  http://127.0.0.1:9236/ui. `build.cmd` / `build.sh` /
  `scripts/build-all.py` now produce Windows + Unix + Android in
  one run.

## New in v2.3.15 - real addresses + gate persistence + human announce

- **Real LAN IPs everywhere** (Connect panel + ADMS device hint) -
  no more `<this-pc-ip>` placeholders.
- **Gate screen remembers** dark/light, sound and announce (last
  used, restored on open; dark is the default).
- **Human name pronunciation:** Md = "M D", Mst = "Mist",
  Mrs = "Misses" - names are spoken word by word at a natural rate.

## New in v2.3.14 - theme overhaul (the v26 design)

- **Complete UI refresh:** pro-UI card system, shorter labels,
  Reports split into Daily Summary / Month Calendar / Range
  Statistics, About + Diagnostics separated, a rebuilt dark-mode
  Live gate screen (live clock, avatar initials, animations), a
  sectioned device dialog with Enabled switch + Location, and a
  redesigned Organization panel. No API changes - pure UI.

## New in v2.3.13 - auto user sync from the school site

- **The site pushes its user list to AdvAttend automatically:**
  `GET /biometric/users` (ships as `docs/site/Biometric.php`) returns
  everyone — staff role-wise and students (current session) with
  class/section. AdvAttend's Users pull creates or updates people
  (groups auto-create, External codes fill) and matches existing
  people by **External code**, so CSV imports and the sync coexist
  without duplicates.

## New in v2.3.12 - server-side pagination (10k-rows hang fixed)

- **The Attendance Log now loads one page at a time** (25 / 50 / 100 /
  250 rows, Prev / Next, page counter) with server-side search
  (name / ID / device) and a one-pass SQL summary (punches, people,
  unknown, check-ins, check-outs). The browser never renders
  thousands of rows again — the console stays responsive at 10k+
  punches/day. SQLite was never the bottleneck (indexed counts are
  milliseconds); the old "load them all" table rendering was.

## New in v2.3.11 - ghost people fix (demo purge completed)

- **Demo purge removes the demo PEOPLE too:** the seeded demo persons
  and their punches used to stay behind after the first real import —
  showing up as "people" in the Attendance Log that match nothing and
  can never relay to a site. Now the purge removes demo persons, their
  punches and shift/leave rows (exact user_id + name match, so a real
  person reusing a demo ID is never touched).
- **"People" stat shows unknowns:** the Attendance Log summary now
  reads e.g. "People 37 (17 unknown)" with a tooltip: an unknown ID
  has no External code, so a relay can never match it — delete the
  stale punches or add the person.

## New in v2.3.10 - alignment save fix, classic sound, tab memory

- **Website relay group alignment saves properly:** the top **Save
  settings** on the Settings page now saves the whole Website relay
  form (URL, site key, format, dedup, group alignment, group filter)
  — previously only the small Save inside that card saved it, so the
  alignment went blank after reload. A dedicated **Save alignment**
  button now sits right under the alignment table too.
- **Classic gate sound back:** one clean beep for every punch
  (check-in and check-out alike) — the v2.3.7 dual in/out tones are
  gone by request.
- **Tab survives reload:** the console remembers the panel you were
  on and returns there after a page reload (session-scoped) instead
  of jumping to the dashboard.

## New in v2.3.9 - role-wise staff groups + preset fix

- **Role-wise staff groups:** the school site sets staff attendance
  per **role** (Admin, Teacher, Accountant, Librarian, Receptionist,
  Super Admin) — AdvAttend now ships one group per role (new hubs
  seeded, existing hubs updated once automatically). Route, report
  and align per role; the site applies each person's own role ranges
  by itself.
- **Advanced School preset fix:** the preset now relays **every
  punch** (was first-per-day) so the site records in AND out times.

## New in v2.3.8 - site key auth for Advanced School (matches the updated source)

- **Site key support:** the updated smart-academy `/biometric` endpoint
  checks `$config['biometric_key']` as `?key=...` — AdvAttend now sends
  the destination's token automatically as `?key=` for the Advanced
  School format. **One key per school:** each relay destination carries
  its own key (or paste it in the URL). Manual URLs with `?key=` are
  never double-keyed.
- **Docs re-synced with the live GitHub source:** hardened endpoint
  (field validation, UUID/bigint-safe charset), the full HTTP response
  table (400/401/403/404/422), staff in/out times now built in
  (`biometric_min_gap`, `biometric_staff_present_type` config) and an
  expanded troubleshooting matrix.

## New in v2.3.7 - distinct check-in/out sounds + full integration docs

- **Different gate sounds:** check-in = one high beep; check-out = two
  low beeps (instantly recognisable without looking). The sound toggle
  plays both so staff can learn the difference.
- **Full integration documentation** for Advanced School Management
  (the CodeIgniter source): `docs/ADVANCED-SCHOOL-INTEGRATION.md` -
  user process AND technical process (endpoint, payload, lookup SQL,
  student_attendences vs staff_attendance tables, response codes, curl
  tests, staff in/out-time customisation, troubleshooting).

## New in v2.3.8 - advanced-school rebrand, auto-aligned groups, backups, performance

- **Code-level rebrand:** the payload format id is `advanced-school`
  everywhere (constants `ADVANCED_SCHOOL_*`); v2.3.2-v2.3.5 configs with
  `smart-school` migrate automatically on boot - nothing breaks.
- **Auto-aligned groups on import / sync:** `Group / Sub-group` paths
  (`Student / Class 1-A`, `Teacher / Math`, `Staff / Library`...) from CSV
  imports and users-pull are split, and missing groups auto-create - every
  model aligns itself. UUIDv7 **and** bigint external codes both work.
- **Huge-data performance:** bulk imports = one batch insert (no per-row
  fsync, no more hub hang); WAL tuned (32 MB page cache, memory temp store).
- **Full backups:** auto-schedule (on/off + interval + keep) and Backup now -
  a .zip of the whole database + config.json; list / download / delete in
  Settings. Multi-tenant: one hub per tenant data folder (`ADVATT_DATA`).
- **Demo data auto-removal** on the first real import / users sync (plus a
  manual button); **Live gate screen:** Turn announce on/off (spoken names).

## New in v2.3.5 - schema-level model alignment (no per-person mapping)

- **Group alignment instead of per-person mapping:** each relay destination
  carries ONE map per group - the model/type value your software expects
  (patient, doctor, student, staff...), the site's unique-code **column name**
  (patient_id, admission_no, employee_no) and where the code comes from.
  A single template with `{code}`, `{type}` and the **`{code_column}` key**
  serves every model at once: one payload arrives as `{"patient_id": "P001",
  "type": "patient"}`, another as `{"doctor_code": "D017", "type": "doctor"}`.
- **Person codes are plain fields:** each user has an **External code**
  (admission / employee / patient number) plus Class and Section - editable
  in Personnel, in the users CSV import/export and in the users-pull sync.
- **v2.3.4:** group routing (students to one endpoint, staff to another)
  + Advanced School rebrand. **v2.3.3:** (per-person ID mapping - replaced
  by this schema-level design).

- **Students AND staff in one system:** every relay destination (and the
  primary relay) can be limited to chosen **groups** - students to one
  endpoint (day-wise, admission numbers), teachers &amp; staff to another
  (every punch, employee numbers) - all from the same devices, at the same
  time. Reports, month matrix, late/early and overtime cover everyone.
- **Advanced School rebrand:** the school preset is now **Advanced School**
  (the software formerly named Smart School) - same payload format, updated
  everywhere. Full step-by-step setup guide: `docs/ADVANCED-SCHOOL-GUIDE.md`.

## New in v2.3.3 - ID mapping + any-brand connectors

- **ID mapping (device user &#8596; your software's code):** keep ANY User ID
  on the devices; map each person to the code your software expects
  (Admission No, Student ID, Employee No, Staff code - any label). Each
  relay destination picks which code to send; unmapped people fall back
  to their PIN, and one code can never belong to two people (guarded,
  UNIQUE in the DB). Manage with filters, search and CSV bulk
  import/export in Connect → ID mapping.
- **Any brand:** brand-neutral connectors - Advanced School or any other
  school management brand, HR & payroll, hospital, ERP, all at once.

## New in v2.3.2 - the universal software connector

- **Payload formats on the relay:** *Advanced School* (`{uid, user_id, t, ip,
  serial_number}`, one POST per punch - exactly what its own tool sends),
  *Custom template* (map your own fields for any HR / hospital / ERP:
  placeholders like `{user_id} {ts} {date} {time} {device}`), or the
  AdvAttend batch envelope (default). See `docs/CONNECT-SOFTWARE.md`.
- **Replace the Smart School Biometric Attendance App:** preset + day-wise
  first-punch mode; no license server, no internet dependency, offline
  outbox with retry, multi-device.
- **Multiple destinations at once:** Connect tab → Software connectors -
  every punch goes to all enabled targets, each with its own URL, token,
  format and dedup, each retried independently.
- **Day-wise dedup:** "first punch per person per day" per destination.

## New in v2.3.1 - month matrix v2 + searchable selects

- **Month calendar matrix (theme-demo v3.7):** custom From-To range (up
  to a year, multi-month), weekday initials, Hide weekends, sticky
  per-person totals (P/L/H/A/V/W/Att.) and an "All users" footer row -
  plus a real .xlsx Excel export generated fully offline.
- **select2-style searchable selects:** data-heavy dropdowns (people /
  devices / groups, 50+ rows) turn into searchable combos with keyboard
  navigation; only the first 60 matches render, so big lists stay fast.

## New in v2.3.0 - the v3.4 theme, group schedules and the all-new Schedules & shifts

- **Group schedules:** a weekly timetable per group (group / sub-group) -
  day on/off, multi-slot days, copy to working days, CSV export. Server-saved.
- **All-new Schedules & shifts:** pick people -> pick time slots -> choose
  when (every day / weekly / dates / rotate), a calendar with hour totals
  and clash detection, a one-tap day picker dialog, clone weeks, copy a
  person, CSV import/export, undo. Group hours are the engine default;
  assignments and per-day overrides beat them.
- **Groups & sub-groups:** categories are Groups, departments are
  Sub-groups - managed from the Organization panel with Hours / Assign
  shortcuts.
- **Pro tables everywhere:** pagination, row selection + CSV export,
  filter, column show/hide, click-to-sort headers.
- **Shift & Holiday quick edit** with 24-hour bars; **Attendance Log**
  live stats + search + date presets; **daily summary status filter**.
- **API:** /api/group-schedules, /api/shift-assign (validated + audited),
  planner v2.3.0 model with auto-migration from v2.2.x state.

## New in v2.2.6 - true mobile UI, full delete options, multi-mode devices, DB indexes

- **Works on phones, properly:** the sidebar now opens on a phone
  (menu button -> drawer), table rows show their column names, forms and
  buttons are finger-sized, dialogs scroll, the planner fits the screen.
- **Complete delete coverage:** punches (single row or the whole
  filtered range), categories, console accounts - all guarded and
  audited. Deleting a person now also cleans its schedules, leaves and
  pending corrections.
- **One device, many modes at the same time:** pull + push (+ simulator)
  can run together on the same device; tick any combination. A pull-only
  device that starts pushing gets push added automatically.
- **15 database indexes** + range-scan queries: dashboards, logs and
  reports stay fast past 100k punches. Persons/users lists load from an
  indexed, case-insensitive name sort.
- **UI bug fixes:** restored the broken script structure (a missing
  brace), removed the duplicate sidebar entry, indexed the LIKE queries.

## New in v2.2.5 - connect & manage from any phone or PC

- **Home QR code + token pass** (the AdvPrint way): Dashboard card
  "Connect from mobile" shows the hub's LAN address + QR. One tap on
  "Pass token to my phone" creates a single-use 10-minute pairing pass;
  scan it (or open the pair link) and the console opens on the phone
  already logged in - no password typing. Stop any pass with one click;
  everything is audited.
- **Same network, no restriction:** phones / tablets / other PCs open
  `http://<pc-ip>:9236/ui` with full rights. Optional: restrict the
  console to specific IPs in Settings > Access from the network (empty
  = everyone; device push `/iclock` and 127.0.0.1 always allowed).
- **Mobile-friendly UI:** every table scrolls inside its card on small
  screens; the layout reflows to one column on phones.
- Pure-stdlib QR engine in the hub (`GET /api/qr.svg?d=...`) - offline,
  no CDN, verified against a reference QR library and a real reader.

## Build (one command)

    Windows:  build.cmd        (checks Python + NSIS, builds exe+deb+sums;
                                install NSIS first: winget install NSIS.NSIS
                                for the proper Windows installer)
    Anywhere: python3 scripts/build-all.py   (or: sh build.sh)

Steps: sync hub copies -> embed console -> compile gate -> live smoke
(includes the website-relay loop against a mock website) -> stage ->
**Setup EXE** (NSIS if makensis exists - the AdvPrint way; otherwise
the shipped 7-Zip SFX module) -> **.deb** -> SHA256SUMS.
dist/ contains EXACTLY the two installers - no zips.
MIT licensed - Bit Dream IT.
