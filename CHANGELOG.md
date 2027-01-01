# AdvAttend - changelog

## v2.3.16 - 2026-12-31 (ANALOG CLOCK GATE + BRANDING + ANDROID APK)

- **Gate screen = an analog clock (the v27+v28 design):** the
  initials avatar is replaced by a full SVG clock - gradient rim,
  numbers 1-12, 60 minute marks, hour/minute/second hands with a
  smooth sweep (requestAnimationFrame; honours
  prefers-reduced-motion). Own styles for light and dark faces. The
  gate panel is built once; punches update only the text with a fade
  (the pop-in animation and initials() are removed). New-punch
  polling: every 2 seconds (was 3).
- **Branding:** header + gate read "AdvAttend by Bit Dream IT -
  Innovative IT Solutions".
- **Android app (tool/android):** main.py + buildozer.spec package
  the SAME stdlib-only hub as an APK (service_only bootstrap,
  python3 + pyjnius, INTERNET/storage permissions). The phone runs
  the hub with its data in <storage>/AdvAttend, opens the console in
  the browser, and devices can point at http://<phone-ip>:9236.
  scripts/build-all.py step 9 stages the complete APK project (with
  the CURRENT hub) into dist/android/ and builds the APK into dist/
  when buildozer is on the build host - so build.cmd / build.sh now
  generate Windows + Unix + Android in one run.

## v2.3.15 - 2026-12-31 (REAL ADDRESSES + GATE PERSISTENCE + HUMAN ANNOUNCE)

- **Real server addresses, no placeholders:** /api/templates now
  returns the hub's actual LAN IPs (lan_urls + a push_url with the
  real IP). The Connect panel's LAN URL and the device-setup ADMS
  hint show a copy-paste-ready `http://<real-ip>:9236/iclock/cdata`.
- **Gate screen remembers the last used state:** Dark/Light mode,
  sound and name-announce persist (localStorage) and are restored
  when the gate opens; the gate now DEFAULTS to the dark cockpit
  design (the "just set it" experience).
- **Human name pronunciation:** spokenName() maps Md -> "M D",
  Mst -> "Mist", Mst./Mrs -> "Miss/Misses", Mr -> "Mister", says
  2-3-letter all-caps tokens letter by letter, and the utterance
  is paced at rate 0.94 with an English voice match - "Mst Tahmina
  Akter Tuli, checked in" now sounds like a person announcing at
  the gate, not a robot spelling letters.

## v2.3.14 - 2026-12-31 (THEME OVERHAUL - THE V26 DESIGN)

The complete v26 UI, applied to the product 1:1:

- **New visual system:** stronger cards, a 700-line pro-UI layer,
  shorter sharper labels everywhere (Punch URL, Site key, Data
  format, Group mapping, Send only these groups, Offline Queue,
  Sync Log, Data Flow, Startup & Service, Network Access...).
- **Reports split into three focused pages:** Daily Summary, Month
  Calendar and Range Statistics (new panels + sidebar items) -
  the month matrix is a CSS grid with sticky headers, weekend
  toggle is now a real button, custom From/To range export.
- **About and Diagnostics are separate panels:** the new
  Diagnostics panel (sidebar + menu) holds the doctor self-check,
  the audit trail and the system log; About is just version +
  release notes.
- **Rebuilt Live gate screen:** dark cockpit design with a live
  clock, per-person avatar initials, check-in/check-out card with
  fresh-punch animation, a 29-person recent list, a connection
  status pill and its own Dark / Light mode toggle (remembered per
  browser). Classic single beep + announce stay.
- **Device edit dialog redesigned:** sectioned (Device /
  Connection / Modes), a real switch for Enabled and a Location
  field - wired to the existing API (location + enabled have been
  in devices/save since v2.2.6; verified live: saving persists
  both).
- **Organization panel redesigned** (titled forms for New group /
  New sub-group), device cards with status chips + tag pills,
  Quick edit with proper field labels on phones, sticky table
  headers on all report pages.

## v2.3.13 - 2026-12-31 (AUTO USER SYNC FROM THE SCHOOL SITE)

- **New site endpoint `GET /biometric/users`** (ships as
  `docs/site/Biometric.php` alongside the punch receiver): returns
  EVERYONE in one JSON array - staff role-wise (employee_id,
  name, role name as category, department) and students of the
  current session (admission_no, name, Student, class, section).
  Protected by the same shared key (X-AdvAttend-Token header or
  ?key=).
- **AdvAttend users pull understands it end-to-end:** set the
  Users list URL to `https://your-school/biometric/users` and the
  interval - the hub sends its token as a header AND appends
  `?key=` (Advanced School format), auto-creates missing groups
  (role groups + Student), fills External codes (admission_no /
  employee_id) and class/section.
- **No duplicates - match by External code:** an existing person
  (e.g. imported from CSV with a device PIN user_id) is matched by
  ext_code and UPDATED in place; the sync never creates a second
  row for the same human. class/section are updated too.
- Smoke test: mock /users returns a student + a teacher; asserts
  group/class/section/ext round-trip and the no-duplicate update
  (+3 checks).

## v2.3.12 - 2026-12-31 (SERVER-SIDE PAGINATION - THE 10K-ROWS HANG IS FIXED)

Reported live: with 10,900 punches/day the whole console froze -
"it load data table all data... more then 10k it hang full tool not
respond when click any where".

- **Root cause:** the Attendance Log rendered EVERY matching row
  (up to 800) into the DOM and the v2.3.0 client-side table paginator
  walked all of them on every click/mutation - thousands of hidden
  `<tr>` with checkboxes made every interaction O(all rows).
- **Fix - server-side pagination (the DataTables "server-side
  processing" pattern):** `/api/logs` now takes a page `limit` +
  `offset` and returns `total` + a `stats` aggregate (punches,
  people, unknown IDs, check-ins, check-outs) computed in ONE indexed
  SQL pass. The console's Attendance Log shows one page at a time
  (25 / 50 / 100 / 250 per page, Prev / Next, "Page X of Y - N
  punches in range"), and the search box (name / ID / device) is
  pushed to the server (debounced). The log table is excluded from
  the client paginator (data-nopg).
- **Why not a different database:** SQLite was never the bottleneck -
  its indexes (ts, user_id+ts, person+ts, device+ts) count a full day
  in a few ms at 100k rows. The killer was the DOM; now the browser
  holds at most 250 rows whatever the table size.
- Backward compatible: `/api/logs` without offset behaves as before
  (limit only) - old API clients keep working.

## v2.3.11 - 2026-12-31 (GHOST PEOPLE FIX - DEMO PURGE COMPLETED)

Reported live: "37 people in the Attendance Log but only 20 users" —
punches kept arriving for IDs that have no person in Personnel.

- **The demo purge now removes the seeded demo PEOPLE too:** before
  v2.3.11 only the demo devices were removed — the 12 demo persons
  and their 7 days of seeded punches stayed, and every "People"
  count and report row carried ghosts that match nothing and can
  never relay to a site. The purge (first bulk import / users-pull /
  the Settings button) now deletes the demo persons, their punches
  and their shift/leave rows. Safety: a demo person is matched by its
  EXACT seeded user_id + name pair, so a real person who happens to
  reuse an ID like 1001 is never touched.
- **Attendance Log "People" stat shows unknowns:** "People 37 (17
  unknown)" with a tooltip explaining that an unknown ID carries no
  External code, so a relay can never match it on the site — delete
  the stale punches or add the person.
- Smoke test: demo-purge section extended (+3 checks: demo persons
  removed, ghost-free, real person with a demo-like ID survives).

## v2.3.10 - 2026-12-30 (ALIGNMENT SAVE FIX + CLASSIC SOUND + TAB MEMORY)

User-reported fixes on the Website relay settings page:

- **Group alignment now saves from the top Save settings button:**
  the Settings page's top **Save settings** only saved theme /
  simulator / auto-absent / allowed IPs — the Website relay form
  below it (URL, site key, format, dedup, **group alignment**, group
  filter) was only saved by the small Save inside that card. Filling
  the alignment and pressing the top button looked successful but
  saved nothing; after reload the table was blank. The top button now
  saves BOTH forms, and the alignment section has its own
  **Save alignment** button as well.
- **Classic gate sound restored:** every punch plays the same single
  clean beep (880 Hz, 0.15 s — the pre-v2.3.7 sound); the distinct
  in/out tones of v2.3.7 were reverted by request. The sound toggle
  plays one beep.
- **Tab survives reload:** the console stores the active panel and
  returns to it after a page reload instead of resetting to the
  dashboard (session-scoped — a new browser tab starts on the
  dashboard).
- Website relay help text corrected: Advanced School format needs
  **every punch** (in AND out times), not day-wise first punch.

## v2.3.9 - 2026-12-30 (ROLE-WISE STAFF GROUPS)

The school site sets staff attendance **per role** (its Staff
Attendance Setting screen has one range table per role: Admin,
Teacher, Accountant, Librarian, Receptionist, Super Admin) — so
AdvAttend's groups now mirror that structure.

- **One group per staff role ships by default:** Teacher, Accountant,
  Librarian, Receptionist, Admin, Super Admin (next to Student /
  Staff / Visitor). New hubs seed them; **existing hubs get them
  added once automatically** on boot (a group you delete afterwards
  is never re-added). Route per role, report per role (late Teacher
  vs late Receptionist), align per role — the site applies each
  staff member's own role ranges by itself, so nothing about the role
  is sent in the punch; only the employee ID travels.
- **Advanced School preset fix:** the preset relayed only the FIRST
  punch per day — but the site needs every punch to store in AND out
  times. It now sends **every punch** (matching the guide).
- Guide updated role-wise: group list mirrors the site's roles,
  per-role alignment rows (all `staff` / `employee_id` / External
  code), split-schools example lists every staff-role group instead
  of just [Teacher, Staff].

## v2.3.8 - 2026-12-30 (SITE KEY AUTH - MATCHES THE UPDATED SMART-ACADEMY SOURCE)

The smart-academy GitHub source now ships a hardened `/biometric`
package; AdvAttend speaks it natively.

- **Site key (`?key=`) support:** the endpoint validates
  `$config['biometric_key']` with `hash_equals`. AdvAttend sends it
  automatically: when a destination (or the primary relay) uses the
  **Advanced School format** and has a token, the relay URL gets
  `?key=<token>` appended (never duplicated if the URL already carries
  a key). So **each destination = one school = one key** — different
  schools with different keys at the same time, and multi-tenant hubs
  stay isolated. `Test` buttons use the exact same URL.
- **Response handling aligned with the new codes:** 401 (key),
  403 (disabled / device not registered), 404 (no student or staff
  found), 422 (attendance setting), 400 (missing/invalid field) — all
  non-2xx keep the punch in the outbox with retry, nothing lost.
- **Docs re-synced with the live repo** (verified against the current
  `Biometric.php` / `Staffattendancemodel.php`): key setup, updated
  response table, `user_id` charset (UUIDv7 + bigint safe), and staff
  in/out times are now **built in** via `biometric_min_gap` /
  `biometric_staff_present_type` config (the old code customisation was
  replaced by a config-only section).
- **ADVANCED-SCHOOL-INTEGRATION.md rewritten as the complete merged
  process** (site prep + AdvAttend + test + go live), using the real
  settings screens: General Setting → Attendance Type (biometric
  enable, Devices list, Class Attendance Time, Student P/L/F ranges
  per class-section, Staff P/L/F/SH ranges per role), CSRF
  `csrf_exclude_uris` note, curl with `?key=` in the URL, exact outbox
  retry schedule (30s → 1h, 10 tries ≈ 3h), and per-school key /
  one-hub-per-tenant guidance.
- Console: token fields relabeled **Site key / token** with the
  `advatt_...` example.
- Smoke test: **269 checks** (+6: ?key auto-append on relay + payload
  shape through the keyed URL, cleanup).

## v2.3.7 - 2026-12-30 (DISTINCT GATE SOUNDS + FULL INTEGRATION DOCS)

- **Different sounds for check-in and check-out (Live gate screen):**
  - check-IN = one short high beep (880 Hz),
  - check-OUT = two lower beeps (520 Hz, small gap) - instantly
    recognisable at the gate without looking at the screen.
  - The sound toggle now plays both tones so staff can learn the
    difference; softer envelope (fade-out) on both.
- **Full integration documentation for the real Advanced School
  Management source** (the CodeIgniter project): new
  `docs/ADVANCED-SCHOOL-INTEGRATION.md` with:
  - **Part 1 - user process** (8 steps): site settings (biometric +
    device serials), groups, users with External codes (admission_no
    / employee_id), one relay destination with per-group alignment,
    verification, daily operation.
  - **Part 2 - technical process**: the site's `/biometric` endpoint,
    the exact payload, the site's own lookup SQL (staff by
    `employee_id`, students by `admission_no` - one UNION query),
    where rows land (`student_attendences` with in_time/out_time vs
    `staff_attendance` one row/day), all response codes, a curl test
    recipe and multi-tenant / UUIDv7 notes.
  - **Part 3 - customisations + troubleshooting**: drop-in code for
    staff in/out times (SQL + model override), per-device group
    routing, split destinations and a 6-row troubleshooting matrix.
  - Console docs line + guide cross-link updated to point at it.
- Smoke test: 263 checks (unchanged - this release is UI sound + docs;
  verified by browser checks of the dual-tone gate screen).

## v2.3.6 - 2026-12-30 (ADVANCED-SCHOOL REBRAND, AUTO-ALIGNED GROUPS, BACKUPS, PERFORMANCE)

- **smart-school -> advanced-school, code level:** the payload format
  id is `advanced-school` everywhere (constants
  `ADVANCED_SCHOOL_FORMAT` / `ADVANCED_SCHOOL_FIELDS`, console values,
  docs). The legacy `smart-school` value from v2.3.2-v2.3.5 configs and
  relay_target rows is still accepted and **migrated automatically on
  boot** (config + DB), so no setup breaks.
- **Auto-aligned groups (import / sync):** user data from other
  software carries group paths like `Student / Class 1-A`,
  `Teacher / Math`, `Staff / Library`, `Visitor / Front desk`. Both the
  CSV import and the website users-pull now:
  - split `Group / Sub-group` paths automatically (`category` /
    `group` / `type` columns all understood; literal `null` values
    treated as empty);
  - **auto-create missing groups** (exact case-insensitive match),
    so the whole model structure aligns itself on the first import;
  - update the group on re-sync when the site changes it.
- **UUIDv7 + bigint external IDs:** external codes (and any mapped
  code) are plain text, so sites whose models use UUIDv7 ids and sites
  using bigint ids both work at the same time - no conversion needed.
- **Huge-data performance:** the CSV import runs as ONE batch insert
  (executemany + single commit) instead of a commit per row - the hub
  no longer hangs on thousand-row files; SQLite tuned (WAL kept,
  ~32 MB page cache, in-memory temp store).
- **Full backups (new):** `run_backup()` zips a consistent SQLite
  snapshot + `config.json` into `DATA_DIR/backups/`. Auto-schedule in
  Settings (on/off, interval hours, keep-count) + **Backup now**;
  list / download / delete backups from the console.
  `GET /api/backups`, `POST /api/backup/run|delete`,
  `GET /api/backup/download?name=`.
- **Demo data auto-removal:** the first bulk import (>=5 new persons)
  or users-pull (>=5 new) removes the seeded simulator devices and the
  "(real example)" row, disables the simulator and never re-seeds them
  (`demo_purged` flag). Manual: Settings button or
  `POST /api/demo/purge`.
- **Live gate screen:** new **Turn announce on/off** button - each
  punch is spoken aloud ("Rahim Uddin, checked in") using the
  browser's built-in speech synthesis (offline), beside the existing
  sound toggle and Close.
- Docs: `docs/ADVANCED-SCHOOL-GUIDE.md` + `docs/CONNECT-SOFTWARE.md`
  updated (multi-tenant note: one hub per tenant data folder via
  `ADVATT_DATA`; UUIDv7/bigint note; backup & demo sections).
- Smoke test: **263 checks** (format-id rebrand + legacy migration,
  group-path auto-create import, backup run/list/delete, demo purge).

## v2.3.5 - 2026-12-30 (SCHEMA-LEVEL MODEL ALIGNMENT - no per-person map)

The per-person ID mapping table is GONE, replaced by a professional
schema-level design: align each group once, never each person.

- **Group alignment (per relay destination):** one map per group -
  `{ "<group_id>": {"type": ..., "col": ..., "from": ...} }`:
  - `type` - the model / user-type value your software expects
    (patient, doctor, referrer, contract, student, staff...). Sent
    as `{type}`; defaults to the group name.
  - `col` - the unique-code **column name** your software uses for
    that model (patient_id, doctor_code, admission_no). Sent as
    `{code_column}`, so template KEYS are filled too - one template
    serves every model on one site.
  - `from` - `pin` (device User ID) or `ext` (the person's external
    code field).
- **New placeholders:** `{code}` (identity for that destination:
  external code or PIN - never lost), `{type}`, `{code_column}`,
  `{ext_code}`, `{group}`, `{subgroup}`, `{class}`, `{section}`.
  The Advanced School format now sends `{code}` for uid/user_id.
- **Person fields instead of a mapping table:** `ext_code`, `class`
  and `section` are plain columns on users - in the person modal, the
  users table (Ext code column), CSV import (`ext_code`, also accepts
  `admission_no` / `employee_no` aliases) and export, and the
  users-pull sync. Existing person_links data is migrated into
  `ext_code` automatically on first boot.
- **Removed:** the per-person ID mapping card + `/api/links*`
  endpoints (v2.3.3 design) - superseded by this.
- **Docs:** CONNECT-SOFTWARE.md and ADVANCED-SCHOOL-GUIDE.md rewritten
  around the alignment workflow (multi-model sites: hospital with
  Patient / Doctor / Referrer / Contract / Staff in one table).
- Smoke test: **242 checks** (re-aligned: ext_code round-trip,
  alignment stored, one template -> two model payloads, PIN fallback,
  website_align, group routing kept).

## v2.3.4 - 2026-12-30 (STUDENTS + STAFF TOGETHER, ADVANCED SCHOOL REBRAND)

AdvAttend now runs **student and staff (teacher / other user)
attendance at the same time** - one hub, the same devices, routed per
group - and the school preset is renamed **Advanced School**.

- **Per-group relay routing:** every relay destination (and the primary
  relay) gets an "Only send these groups" filter (checkboxes in the
  console):
  - students -> one endpoint, day-wise first punch, admission-number
    mapping;
  - teachers + staff -> another endpoint (or the same one), every punch,
    employee-number mapping - simultaneously, from the same devices.
  - Leave all unchecked = every person (previous behavior, no change
    for existing setups; `groups` column added to `relay_targets`,
    `website_groups` config for the primary relay).
- **Rebrand: Smart School -> Advanced School** everywhere (preset name,
  format label, docs, guides). The payload format id stays
  `smart-school` so existing configs keep working unchanged.
- **Step-by-step guide:** new `docs/ADVANCED-SCHOOL-GUIDE.md` - the full
  setup from zero to live student + staff attendance: install, groups,
  people import, devices, ID mapping, relay routing, reports,
  maintenance - every step with the exact console screens.
- Reports already cover everyone per group: daily report, month
  matrix, late-in / early-out, absent and overtime work for students
  and staff alike (each person is in a group; each report shows it).
- **API:** `groups` (JSON array of group ids) on `/api/relays/save`;
  `website_groups` on `/api/website/save`; `GET /api/website` and
  `/api/website` targets carry `groups`.
- Smoke test: **246 checks** (+17: groups stored, student delivered /
  teacher filtered, groups cleared -> everyone, cleanup).

## v2.3.3 - 2026-12-30 (ID MAPPING + ANY-BRAND CONNECTORS)

- **ID mapping - device user &#8596; your software's code:** the old
  Smart School tool forced device User ID = Admission Number (re-enroll
  everyone). AdvAttend now keeps **any** PIN on the devices and maps
  each person to the code the target software expects:
  - New `person_links` table (person, kind, ext_id) with
    `UNIQUE(person_row, kind)` + `UNIQUE(kind, ext_id)` - a code can
    never belong to two people, so no conflicts are possible.
  - **Kind** is a free label you choose: admission, student, employee,
    staff, or anything your software calls it.
  - **Per-destination "Person ID to send"** (`id_source`): `pin`
    (device User ID as enrolled - default, zero-change) or
    `link:<kind>` (send that person's mapped code). The primary relay
    and every relay target each choose their own, so one punch can
    carry the admission number to the school app and the employee
    number to payroll at the same time.
  - Unmapped people fall back to their PIN (a punch is never lost),
    and the original PIN always rides along as `{pin}` (new template
    placeholder) plus the `pin` field in the batch envelope.
- **Connect tab → ID mapping card:** add / edit / delete mappings,
  filter by kind, free-text search, CSV **bulk import**
  (`user_id,kind,ext_id`) and CSV **export** - schools with hundreds of
  students map in one paste. Kinds are suggested in a datalist and
  offered as "Person ID" options everywhere.
- **Brand-neutral connectors:** the connectors UI no longer leans
  school-only - Smart School or **any other** school management brand,
  HR & payroll, hospital / clinic, ERP. New "School ERP (any other
  brand)" preset alongside Smart School / HR / hospital.
- **API:** `GET /api/links` (+kinds), `POST /api/links/save|delete|
  import`, `GET /api/links/export?kind=`, `id_source` on
  `/api/relays/save` and `/api/website/save` (documented in
  docs/API.md; mapping walk-through in docs/CONNECT-SOFTWARE.md).
- Smoke test: **212 checks** (+7: mapping CRUD, conflict rejection,
  relay sends the mapped code, `{pin}` preserved, CSV import).

## v2.3.2 - 2026-12-30 (UNIVERSAL SOFTWARE CONNECTOR - replace any tool)

The connector update: AdvAttend can now replace the *Smart School
Biometric Attendance App* and feed **any** software - school, HR,
hospital, ERP - at the same time.

- **Payload formats on the website relay:**
  - `AdvAttend standard` - the batch envelope `{"app","at","records"}`
    (unchanged default; existing setups keep working).
  - `Smart School` - exactly what the Smart School tool posts:
    `{"uid","user_id","t","ip","serial_number"}`, **one POST per
    punch**, with the device IP + serial filled from the device table.
  - `Custom template` - your own JSON shape, placeholders
    `{user_id} {name} {ts} {date} {time} {punch} {status} {device}
    {device_ip} {device_sn} {source}`; invalid JSON is rejected at save.
- **Day-wise dedup mode:** "first punch per person per day" - later
  punches are not even queued for that destination (matches Smart
  School's day-wise attendance). Per-destination.
- **Multiple relay destinations:** new `relay_targets` table + Connect
  tab → *Software connectors* card - add any number of extra targets,
  each with its own URL, token, extra headers, format and dedup. Every
  punch is delivered to ALL of them; each has an independent retry
  queue (the Outbox now shows a **To** column). Targets get
  create / edit / delete / test endpoints
  (`/api/relays/save|delete|test`).
- **Connector presets** in the Connect tab (Smart School / HR /
  hospital) fill the relay form in one click; `/api/website/test` now
  sends the payload in the *configured* format, so Test now really
  tests what the receiver will get.
- **Outbox upgrade:** `uid` + `day` columns (backfilled for existing
  rows) with an index, so day-wise dedup stays fast on big queues.
- **Docs:** new `docs/CONNECT-SOFTWARE.md` - the Smart School
  replacement walk-through, custom template placeholder table,
  multi-destination guide and the REST / webhook / API-key options.
- **Fixed:** the relay + outbox cards on the **Settings** tab now
  always load fresh values (they were only refreshed from the Connect
  tab before).
- Device logic (pull / push / simulator, mixed modes): **unchanged**.
- Smoke test: **205 checks** (was 185) - new Smart School payload
  shape, day-wise dedup (same day skipped / next day queued), relay
  target CRUD + custom format delivery + test ping.

## v2.3.1 - 2026-12-30 (MONTH MATRIX v2 + SEARCHABLE SELECTS - theme-demo v3.7)

- **Month calendar matrix, rebuilt (theme-demo v3.7):**
  - Month picker OR custom **From / To range** (any span up to one year,
    multi-month headers show day/month).
  - Day headers carry weekday initials; weekend hiding via one checkbox.
  - **Sticky totals per person** - P / L / H / A / V / W counts plus
    "Att." (attended days) in colored, frozen columns; a "Hide totals"
    toggle (also unfreezes screen space).
  - **"All users" footer row** with per-code totals across everyone and
    per-day attendance counts.
  - Sticky name column + sticky header while scrolling, 70-76vh frame.
  - **Excel (.xlsx) export** of the exact matrix - generated entirely
    offline (a pure-stdlib ZIP writer with CRC-32 + frozen panes in
    the sheet) - no library, no CDN.
- **select2-style searchable selects (performance, 50+ options):**
  - Data-heavy selects (Employee leaves, planner copy-person, device
    lists, group filters...) become a **searchable combo** - type to
    filter, arrow keys + Enter, Esc closes.
  - **Lazy rendering:** only the first 60 matches render with a
    "Showing 60 of N - keep typing to narrow down" note, so lists with
    hundreds of rows never slow the console down.
  - Auto-applies to any select that grows past 15 options; person
    selects always use it. The native select stays in the DOM (hidden),
    so .value reads and change events keep working everywhere.
  - Touch-sized rows on phones; the field label still opens the combo.
- Device logic, planner, group schedules, deletes, indexes: unchanged
  from v2.3.0.

## v2.3.0 - 2026-12-30 (THEME-DEMO v3.4: GROUP SCHEDULES + ALL-NEW SCHEDULES & SHIFTS + PRO TABLES)

**A huge theme + feature update - the console now implements the v3.4
design 100%, with everything SERVER-saved (no more browser-only state):**

- **Group schedules (new panel):** a weekly timetable for each group
  (group or group / sub-group). Day on/off, multiple time slots per day
  with clash checking, "Copy to working days", add group, CSV export.
  Stored in a new group_schedules table - every admin sees the same.
- **All-new "Schedules & shifts"** (replaces the old Shift planner):
  - Two tabs: "Group defaults" (group schedules) and
    "Assign & override" (the planner).
  - 3-step assignment: 1. People (filter by group / sub-group / saved
    list, search, select) -> 2. Time slots (library with types, create
    your own) -> 3. When (Every day / Weekly day grid / Pick dates /
    Rotate daily or weekly), "Keep existing and add", "Mark as day off".
  - Calendar with hour totals per person, clash detection (red cells),
    prev/next week, week / 2 weeks / 31 days.
  - Click any day -> the PICKER DIALOG: search slots, one-tap set and
    close, apply to this day / every such weekday / all days shown,
    also apply to the selected people, Day off / Clear / Cancel.
  - Saved assignments list with "Edit again" (loads the rule back into
    the form) and Remove.
  - Clone the previous week / 4 weeks; copy one person's schedule to
    others; per-department "Move here"; manage slots / groups /
    sub-groups (rename, clone, delete); CSV export / import; Undo (20).
- **Engine wiring:** group hours are the DEFAULT for everyone in the
  group; saved assignments and per-day overrides BEAT them; the planner
  now also takes precedence over the assigned shift (which stays the
  fallback). Late / absent / half-day follow the effective windows.
- **Groups & sub-groups everywhere:** categories are Groups, departments
  are Sub-groups. The Organization panel gains a Groups & sub-groups
  card (add group, add sub-group, per-row Hours and Assign shortcuts,
  delete empty groups/sub-groups).
- **Pro tables (every list):** pagination (10-250 rows per page),
  row selection with "Export selected" CSV, a text filter and a
  column show/hide menu; click a header to sort. Users list now loads
  everyone at once (its old pager was removed).
- **Shift & Holiday pro view:** stats row (shifts / night shifts /
  holidays / next holiday) + quick edit rows with 24-hour bars, save
  and duplicate. Attendance Log: live summary cards (punches / people /
  check-ins / check-outs), search and Today / 7 days / 30 days presets.
  Daily summary gains a status filter.
- **New sidebar & branding** (theme-demo menu): Overview / People /
  Devices / Attendance / Reports / System; "Schedules & shifts" one
  entry; header shows "Bit Dream IT - Innovative IT Solution".
- **APIs:** GET/POST /api/group-schedules (+save/delete),
  GET/POST /api/shift-assign (now validated + audited),
  /api/planner/save accepts the v2.3.0 model with full validation;
  old v2.2.x planner state auto-migrates on load.
- **Fixed along the way:** the console's Shift override select and
  roster now really save (the /api/shift-assign endpoint the UI always
  called now validates, 404s on bad ids and audits), the missing
  sidebar </div> that broke the content layout, the group-schedule
  name/n field mapping, drawer/FAB spacing on phones.
- Device logic (pull / push / simulator, any mix), deletes, DB indexes
  and every v2.2.6 fix are unchanged and still included.

**Build-fix (same day - "build failed at 5/8 staging on my Windows PC"):**

- **Root cause:** Windows antivirus (Defender) briefly LOCKS freshly
  extracted .bat / .ps1 files while scanning them (an open editor does
  the same). The staging step's plain copytree then died with
  "[Errno 13] Permission denied" on exactly those script files -
  hub-stop.ps1, install-windows.bat, setup-run.bat,
  UNINSTALL-WINDOWS.bat - and killed the whole build at step 5/8.
- **Every file copy in build-all.py now RETRIES** (~11 s of patience,
  growing waits, names the file it waits for) and only fails with a
  clear message after all retries: close the editor / add the project
  folder to the antivirus exclusion list / re-run.
- **Pre-flight lock check at build start:** warns which files are locked
  BEFORE minutes of work are spent (copies still retry, this is
  information not a blocker).
- setup.nsi version sync also retries (a held-open installer script
  could fail the same way).

## v2.2.6 - 2026-12-29 (TRUE MOBILE UI + FULL DELETE OPTIONS + MULTI-MODE DEVICES + DB INDEXES)

**New in v2.2.6 - the console finally works like an app on phones and
tablets, every list can delete, and one device may run pull AND push at
the same time:**

- **Mobile navigation (fixed):** v2.2.5 styled a menu button but never
  shipped the element - on a phone the sidebar was hidden and could NOT
  be opened. v2.2.6 ships the button (fixed, thumb-reachable, bottom-left)
  plus a proper drawer: dark backdrop, tap-outside / ESC / pick-a-tab
  closes it, resizing to desktop resets it. Every panel is reachable on a
  phone again.
- **Mobile tables with labels:** rows now carry their column names - the
  auto-stamper learns them from each table's header (including rows that
  arrive later), so the phone card layout reads "Name: Karim Hossain"
  instead of a bare pile of values. All inputs/selects/textareas render
  at 16px (no iOS focus-zoom), buttons and rows get finger-friendly
  heights, dialogs turn into bottom sheets that scroll, and the shift
  planner grid compacts so a week fits the screen.
- **Delete options that were missing (v2.2.5 complaint) - now complete:**
  - **Attendance Log:** delete a single wrong punch (row Del) or the whole
    filtered range (Delete filtered - dates + user + device). Admin only,
    full audit entry per delete, reports recalculate immediately.
  - **Categories:** Del button + safe guards (default category and
    categories in use are refused with a clear message).
  - **Console accounts:** Del button (last admin and your own login are
    refused, sessions revoked with the account).
  - Person delete is now thorough: also removes planner schedules, leaves
    and pending corrections of that person (no orphan rows).
- **One device, MANY modes (v2.2.5 request "same device same time pull
  push"):** the Mode field becomes tick-boxes - pull, push, simulator in
  ANY combination on the SAME device at the SAME time. The poller polls it
  (pull) while it also accepts its pushes (/iclock) - punches dedupe
  automatically. A device configured pull-only that starts pushing gets
  "push" added to its modes automatically and visibly. The Test button now
  reports every active mode.
- **DB indexes - faster loads:** 15 indexes (attendance ts / user+ts /
  person / device, persons name / category / department, audit, outbox,
  sessions, corrections, leaves, device_log, sync_log, device_cmds).
  Dashboard "punches today", devices "logs today", day computation and
  log queries switched from full scans (and `LIKE` on ts) to indexed
  range scans. busy_timeout added for concurrent poller + relay + API.
- **UI bug fixes:** the giant script-structure bug (setTab's closing
  brace was missing - half the console JS was accidentally nested inside
  it; now restored and re-validated), duplicate "Visitor passes" sidebar
  entry removed, device cards show one tag per active mode, v2.2.6
  release-notes card in About.

## v2.2.5 - 2026-12-29 (MOBILE QR + TOKEN PASS + MOBILE-FRIENDLY UI + upgrade field-fix)

**New in v2.2.5 - connect & manage from any phone or PC on the network:**

- **Home QR code + token pass (the AdvPrint way):** the Dashboard has a
  new "Connect from mobile" card. It shows the hub's real LAN address
  and a QR code; one tap on "Pass token to my phone" creates a
  single-use, 10-minute pairing pass (6-character code). Scan the QR or
  open the pair link on the phone -> the console opens with admin
  rights, no password typing. Active passes can be stopped at any time;
  every create/redeem/revoke is audited.
- **/pair landing page (public, mobile-first):** shows the hub
  identity, the code, and one big "Connect to this hub" button. Link
  previews never burn the code - pairing only happens on the explicit
  tap. Codes are single-use, expire, and are wiped on redeem/expiry.
- **Pure-stdlib QR generator built into the hub** (/api/qr.svg): byte
  mode, EC level M, QR versions 1-10, auto mask selection. No external
  library, no CDN, works fully offline. Verified module-by-module
  against the reference qrcode library and decoded end-to-end with a
  real barcode reader.
- **Mobile-friendly tables:** every table in the console now scrolls
  horizontally inside its own card on phones instead of breaking the
  page (auto scroll-wrap + touch scrolling + tighter mobile spacing).
  The Dashboard, Settings, Access and Network cards all reflow to one
  column on small screens.
- **Same-network access, no restriction:** the hub already listens on
  all interfaces (0.0.0.0) and answers CORS \* - phones, tablets and
  other PCs on the LAN use the console with full rights. NEW: Settings
  > "Access from the network" shows the PC's live LAN IPs and lets the
  admin optionally RESTRICT the console to specific IPs (empty =
  everyone on the network; /iclock device push and /health stay
  exempt; 127.0.0.1 is always allowed). Includes the one-copy firewall
  command for phones that cannot reach the PC.
- **New APIs:** GET /api/laninfo (LAN IPs + URLs), GET /api/pair/list,
  POST /api/pair/create, POST /api/pair/revoke (admin) and public
  POST /api/pair/redeem (single-use code -> admin session).

**Build-fix (v2.2.5 re-pack, same day) - "build fails on my PC" reports:**

- **Root cause found:** the build's live smoke test always used the
  FIXED port 9236. If an installed AdvAttend hub was already running
  (e.g. v2.2.4 with auto-run ON), the temp smoke hub saw the port busy,
  exited via its own boot guard - and the smoke then silently tested
  the REAL hub: wrong bootstrap token ("session-exchange failed /
  bad bootstrap token"), "UNIQUE constraint failed: devices.sn",
  "user_id already exists" (409) and "punch not accepted" (attendance
  dedupe) on the second build, plus smoke rows landing in the real DB
  and the real Startup shortcut being toggled. Confirmed by both
  pasted build logs.
- **build-all:** the smoke hub now binds a RANDOM free port per build,
  /health gains `pid`, and build-all verifies it is talking to the hub
  IT started (pid + data-dir identity check) - a wrong-hub situation
  now fails loudly with a clear message instead of quietly corrupting.
- **Hub `/api/devices/save` is now sn-safe (upsert):** an empty sn is
  derived from ip:port (or the name); re-saving the same sn edits the
  existing device in place (AdvPrint-style idempotent re-add); moving
  an sn onto another device returns a clean 409 instead of a raw 500.
  This also fixes the console "add device" flow hitting the same crash.
- **Smoke test is rerun-safe:** run-unique person ids and punch stamps
  (no dedupe/UNIQUE collisions on a second run), token read waits for
  the hub's config.json and reports WHICH side mismatched, and the
  machine's original auto-run state is restored after the autostart
  checks.
- `installer/runtime` no longer crashes the staging step in a pure
  source tree (clear skip notice; NSIS still packages it when present).
- Verified: 2 consecutive full builds green, smoke 171/171 + 171/171,
  device-save upsert test 10/10, UI suite 23/23 (desktop + mobile).

## v2.2.5-fieldfix - 2026-12-29 (FIELD-FIX: "Error opening file for writing runtime_bz2.pyd" during upgrade)

**Field report:** the v2.2.3 Setup still showed, on a real upgrade,
"Error opening file for writing: C:\Users\<you>\AppData\Local\Programs\
AdvAttend\installer\runtime_bz2.pyd" (Abort / Retry / Ignore).  The old
AdvAttend was still running, so Windows kept its files locked.  v2.2.5
closes every last way the old copy can survive and turn the upgrade
into an interruption:

- **Setup runs elevated on admin accounts** (RequestExecutionLevel
  highest): an old copy that was started "as Administrator" can now be
  stopped too - user-level kills used to fail silently on it, which is
  exactly the lock that produced the runtime_bz2.pyd dialog.
- **Command-line based kill (hub-stop.ps1 step 3):** catches every
  process the image-name / port / path kills can miss - pythonw.exe
  running advattend.py from any folder, wscript.exe running the START-*
  launchers, any exe running from a ...\AdvAttend\ folder.  The script
  never kills its own caller (own PID + parent PID excluded).
- **Setup stops, then WIPES the old program files before copying**
  (data lives in ~\.advattend and is never touched), and stops again
  right before the copy in case the app was restarted while the wizard
  was open.
- **Friendly retry window instead of the raw file-error dialog:** if a
  file is still locked the Setup explains exactly what to do (close the
  tray icon via Exit, or restart the PC) and offers Retry - it can no
  longer fail mid-copy with Abort/Retry/Ignore.
- **Uninstaller kills first, then deletes** and reports any locked
  leftovers with the fix instead of failing silently.
- **hub-stop.ps1 path bug fixed in the .bat flow:** upgrade_prep called
  "%~dp0install\install\hub-stop.ps1" - a path that never existed, so
  the stop silently never ran.  It now uses the copy sitting next to
  the bat, plus a direct taskkill first (works even when PowerShell is
  blocked by Defender ASR / group policy).
- **Hub restart after install no longer fails silently:** the Setup
  tries the bundled runtime (AdvAttend.exe, then pythonw.exe) and falls
  back to system pythonw; nothing is Exec'd if it does not exist.
- Registry now records DisplayVersion; the uninstall note prints the
  real data folder path.

Verified: full 141-check smoke test green on a fresh data dir, console
embedded into both hub copies byte-identical (md5 match), NSIS script
compiles clean with makensis, A-Z setup guide regenerated for v2.2.5
with fresh screenshots.

## v2.2.3 - 2026-12-29 (UPGRADE NEVER INTERRUPTS + A-Z PRO INSTALL GUIDE)

**Field report:** "when update new version uninstall previous version it
interrupt to install, I needed Full Document step by step how new one
install, device install, api connect, which send other server to receive
data, a2z nothing missing - any non technical person can install and
connect and use this tool easily, full professional guideline with
screenshots, and final full source and document".

### Upgrade-path fixed: the new version installs OVER the old one
The reported breakage: running the new Setup (or the uninstaller of the
old version) while the old hub/tray/GUI processes were still running
left files locked - `rmdir` + `xcopy` hit a locked file and the install
showed "Copy failed - install ABORTED". v2.2.3 makes every upgrade
path interruption-proof:
- **install-windows.bat**: new `:upgrade_prep` step - announces the
  upgrade ("upgrading IN PLACE, all attendance data is KEPT"), makes a
  safety copy of config.json + attendance.db to
  `%USERPROFILE%\.advattend\upgrade-backup`, then stops EVERY AdvAttend
  process from the old folder via hub-stop.ps1 (service, tray, hub,
  GUI, port 9236) before any file is touched. If a file is still
  locked, the old folder is moved aside instead of failing; the copy
  is retried once after a second straggler kill. The install can no
  longer abort with locked files.
- **Setup EXE (setup.nsi)**: `.onInit` now extracts and runs
  hub-stop.ps1 against $INSTDIR BEFORE writing any file; the
  uninstaller stops everything from $INSTDIR before RMDir /r.
- **UNINSTALL-WINDOWS.bat**: passes the program folder AND the portable
  folder to hub-stop.ps1 (before, the folder argument was missing so
  processes survived and the folder could not be removed), retries the
  folder removal 3x with waits, and explains the (harmless) leftover
  case instead of failing silently.
- **install-unix.sh**: upgrade-aware - detects existing data, announces
  "UPGRADING in place - everything is KEPT", saves a safety copy to
  `~/.advattend/upgrade-backup`, then stops the old hub and starts the
  new one. Golden rule shipped everywhere: NEVER uninstall first, just
  run the new Setup over the old version.
- The upgrade keeps logins, employees, shifts, punches, the planner,
  settings and the console auto-login token - data lives outside the
  program folder and is never touched by Setup.

### ROOT-CAUSE FIX: intermittent "Bad request syntax" under keep-alive
Found while verifying this release with a browser + raw-socket stress
suite. The HTTP handler kept its `_drained`/`_raw_body` state on the
Handler instance, which lives for the WHOLE TCP connection - so on a
keep-alive socket the SECOND POST reused the FIRST request's body,
never read the real one, and the leftover bytes were then parsed as the
next request line: an intermittent 400 "Bad request syntax ('{\"state\":…"
that could break a planner auto-save or any POST-heavy session
(all previous versions, v2.2.0-v2.2.2, carried this bug).
- `handle_one_request` now resets `_drained`/`_raw_body` for EVERY
  request and drains anything a handler left unread in a `finally`.
- `send_error` closes the socket on every parser-level 4xx/5xx (no
  reuse of a possibly-desynced connection); handler exceptions and bad
  JSON bodies set `close_connection` too.
- The `/iclock` push route now reads the FULL request body in a loop
  instead of `min(n, 2 MB)`.
- New protocol stress suite: 30 mixed keep-alive requests on one
  socket, true HTTP pipelining, garbage request lines, GET-with-body,
  3 MB oversized bodies, planner-save + punch on one connection -
  9/9 passed after the fix (reproducible failures before it).

### A-Z professional setup guide (for non-technical users)
- New `docs/setup-guide.html` - a complete, self-contained,
  screenshot-rich guide (real console screenshots, numbered steps,
  plain language, zero assumed knowledge):
  1. What AdvAttend is + what you need (5 minutes, no skills)
  2. Install on Windows - every click photographed
  3. **Upgrade from an old version without uninstalling** (the fix
     above, step by step + troubleshooting)
  4. Install on Linux / macOS
  5. First login + changing the default passwords
  6. Add employees and categories
  7. Devices A-Z: test with built-in simulators (zero hardware),
     connect real ZKTeco PULL devices (TCP 4370, device menu keys),
     connect real ZKTeco PUSH/ADMS devices (device web UI -> ADMS
     server address + port), device log and commands
  8. API connect A-Z: create an API key, receive punches from ANY
     other server/software (copy-paste curl / Python / PHP examples
     for POST /api/punch), login-token flow, webhooks, and the
     Website relay that forwards every punch to your website with
     its /iclock receiver endpoint + outbox retries
  9. Daily use: reports, shift planner, approvals, leaves
  10. Backup / restore / reset admin password / troubleshooting table
- The guide ships inside the package (docs/) and as a standalone
  AdvAttend-2.2.3-Complete-Setup-Guide.html file.

## v2.2.2 - 2026-12-29 (ALL FEATURES WORKABLE - FULL VERIFICATION PASS)

**Field report:** "update 2.2.2 and all workable check all feature".

### Every feature verified workable (the v2.2.2 promise)
- API: the smoke test now runs against any port (ADVATT_BASE) and any
  data dir (ADVATT_DATA) - 141 checks, 141 passed, 0 failed on a fresh
  install, covering every GET and POST endpoint the console uses:
  login/roles/sessions, persons + categories, devices + commands +
  device log, shifts, schedule, shift-assign, holidays, the whole
  shift planner (library/groups/rules/days, validation, clashes),
  leaves, visitors, corrections/approvals, overtime, reports
  (daily/range/month/late/absent/OT), exports (attendance,
  transactions, persons), CSV import, sync-log, audit, logs-hub,
  templates, settings, autostart, service, apikeys, webhooks,
  website relay + outbox, org tree, session-exchange, punch and
  punch/batch (verify + workcode through the iclock push route).
- UI: every one of the 31 sidebar tabs (including the nine workforce
  modules f1-f9: shift roster, overtime, leave management, punch
  correction, late/early rules, comp-off, remote check-in, visitor
  passes, device approval - now tested with their <details> groups
  expanded) was visited in a real browser (Playwright): every tab
  renders its panels, has a working loader and leaves ZERO JavaScript
  errors. Login, logout, menubar navigation and all three themes
  (navy / emerald / midnight) re-tested green.

### Fixes found by the verification pass
- **No more 401 noise on the login screen.** The Live tab poller and
  the boot sequence fired /api/sync-log, /api/devices, /api/outbox and
  /api/templates before any session existed, logging four console
  errors on every cold visit. Both now wait for a confirmed session;
  a fresh login screen is completely clean (0 network errors,
  0 console errors).
- **/health now reports the port the hub really serves on.** Starting
  with an explicit port ("serve 9400") used to keep answering with the
  config.json port (9236) everywhere. cli_serve persists the actual
  port via CONFIG.set, so /health, templates and the console agree.
- **Keep-alive hardening.** The router now drains the request body for
  ANY request that carries one (not just POST/PUT), so a pipelined or
  body-bearing request can never leave unread bytes that the parser
  would misread as the next request line ("Bad request syntax").
- Version fallback in _read_version bumped to 2.2.2; all static
  version labels in the console (window chrome, status bar, login
  card) now say v2.2.2 before /api/bootstrap answers.
- Smoke test reads its base URL and data dir from the environment, so
  it can validate an installed instance on any port without touching
  the production data folder.

## v2.2.1 - 2026-12-29 (FULL v2.5 THEME + SHIFT PLANNER + ZKBITIME RULES)

**Field report:** "applying full theme in advAttend and important missing
zkBioTime also implement and complete finally AdvAttend v2.2.1".

### Full v2.5 theme applied (from the uploaded theme-demo)
- The complete theme overlay from theme-demo-v2_5 now ships in the real
  console: the fixed label/flex polish block, the navy light-variant
  tokens, the "ui2" pass (flat buttons, sortable-table headers, mobile
  burger layout rules), the "premium" professional skin (white sidebar
  with a single accent for the active page, flat #2457c5 blue, card
  accent bars, tabular-nums tables, dark login) and the "one control
  style everywhere" pass. Two corrupted selectors in the demo file
  ([hidden] and select:not([multiple])) were repaired on the way in.
- All three themes (navy / emerald / midnight) survive: the premium
  skin re-tints per theme via --a2. Everything still works on older
  Chrome/Edge (no :has/:is-only rules added).

### Shift planner - new module (server-saved)
- New ATTENDANCE sidebar entry "Shift planner": shift library, groups,
  assignment rules (Everyone / Category / Department / Group / Person -
  person wins; replace-or-add slots; rotate daily or weekly; weekday
  ticks; date range), per-person/day click-override, copy previous
  week / 4 weeks / arbitrary range, undo, CSV import & export, clash
  detection (overlapping shifts turn red).
- The demo version only lived in localStorage; v2.2.1 stores the whole
  plan on the hub (GET /api/planner, POST /api/planner/save with full
  validation + audit) so every admin sees the same plan. First start
  seeds the library from the existing shifts table; "Load starter
  shifts" adds the School / Lab / Hospital / Guard starter sets.
- THE ENGINE USES IT: compute_day resolves planner rules per person
  per day (override > rules > assigned shift) and feeds the slots into
  the windows engine - multi-window days from the planner count worked
  minutes inside windows, so lunch is never paid twice.

### Global attendance rules now actually drive the engine
ZKBioTime rules added to the "Late & early rules" panel and enforced
by compute_day (they were saved but never read before):
- grace / early-out / half-day globals fill in for every shift still
  using the shipped defaults; the late flag and early flag thresholds
  (late_min / early_min) now gate the LATE / EARLY flags.
- NEW late -> absent: late beyond rule_late_absent_min marks the day
  ABSENT (0 = off).
- NEW single-punch handling rule_miss_mode: ignore / HALF DAY / ABSENT
  for days with a check-in but no check-out (ZKBioTime miss-out rule).
- NEW rule_max_hours: worked minutes clamp (ZKBioTime max_hrs, 0=off).
- NEW OT multipliers ot_mult_weekday / weekend / holiday stored for
  payroll; NEW alert_late_days / alert_absent_days drive the new
  dashboard "Rule alerts - this month" card (top 20 over threshold).

### Employee master data (ZKBioTime Personnel parity)
- persons gained nickname, gender, birthday, hired_date,
  employment_type (Official / Temporary / Probation / Contract) and
  address - schema migration is automatic (ALTER TABLE, idempotent).
- Add/Edit user form, persons CSV import and persons CSV export all
  carry the new fields.

### Transaction log verification type + work code (ADMS parity)
- The iclock push parser now reads VerifyType and WorkCode from every
  ATTLOG line and stores them (attendance.verify / attendance.workcode,
  automatic column migration).
- Verify mapping follows the ZKTeco PUSH SDK: 0=Password, 1=
  Fingerprint, 4=Card, 15=Face, 20=Face+FP - shown as a chip in the
  Attendance Log (new Verify + Work code columns) and in the new
  /api/export/transactions CSV (the log's Export CSV button).

### Also
- Doctor grew two checks: shift planner state and verify/workcode
  schema. Login screen and About show v2.2.1. VERSION.txt is the one
  version source (hub, console, installers all read it).

# AdvAttend - changelog

## v2.2.0 - 2026-12-28 (SCHEDULES + PAGINATION + RELAY GUIDE + UI POLISH)

**Field report:** relay card has no usage guide; every list loads ALL rows
at once (slow with many users); spacing looks unpolished; and one user
cannot have different schedules per day / several windows per day /
one-off days.

- FLEXIBLE PERSON SCHEDULES (new): Shift & Holiday panel -> "Person
  schedules" card. Per user: a 7-day weekday grid where every day is
  "Shift default" / "Working" (with N time windows per day - e.g.
  09:00-12:30 + 14:00-18:00, lunch not counted as worked) or "Off",
  plus DATE OVERRIDES (off day, extra hours, one-off shift - monthly
  dates included). Resolution: date override > weekday grid > assigned
  shift. Engine (compute_day) uses the windows: worked minutes now count
  punch time INSIDE windows (punches paired into in/out intervals), late
  vs first window start + grace, early-out vs last window end; an
  overridden off day reports status "off".
- persons pagination: /api/persons gained limit/offset/total (default
  unchanged). Employee table now loads 25 per page with Prev/Next +
  "showing X-Y of Z" and a debounced (300 ms) server-side search.
- select2-style person picker: type in Manual punch / Person schedules -
  searches 8 matches as you type, keyboard navigation.
- Website relay guide: "How the relay works - 4 steps" inside the card -
  flow, token headers, optional URLs, test/outbox flow, exact JSON
  payload your receiver gets.
- UI polish: consistent card padding, label spacing, table cell padding,
  picker dropdown, schedule window chips, guide typography.
- smoke grew to 113 checks (pagination, schedule validation 400/404,
  weekly+override roundtrip, OFF day in daily report); browser test:
  pagination page 1->2, picker pick, Friday 2-window schedule saved and
  reloaded from server, relay guide, all 32 views render, zero JS errors.

## v2.2.0 - 2026-12-28 (RELAY CARD ONLY ON SETTINGS + FORM CSS FIXES)

**Field report:** "Website relay card same thing many page it ugly - it
only settings page show needed."

Root cause (DOM audit): panel-sync had one `</div>` too few - it closed
early, so the Website relay card AND the Outbox card sat as direct
children of #content, i.e. OUTSIDE every panel. The tab switcher only
hides .panel divs, so both cards floated under EVERY page (Dashboard,
Employee, Reports, ...), which read as "the same relay card on many
pages".

Fixes:
- relay + Outbox cards moved into panel-settings ONLY (Settings tab,
  after Data & backup). panel-sync (Connect) keeps connection details /
  API keys / templates / webhooks / sync log and is now balanced.
- dashboard status line: "enable it in the Connect tab" -> "Settings
  tab".
- verified in a real browser: walked all 30 unique sidebar tabs -
  zero stray cards on every tab, relay card present ONLY on settings,
  zero JS errors.
- CSS: polish block overrode label.f{display:block}, killing the
  stacked label-over-input layout app-wide (login page showed label
  jammed against the input). Restored flex-column + gap.
- CSS: malformed selector `selectultiple]{...}` fixed to
  `select[multiple]{...}`.
- re-embedded console into both hub copies (byte-identical windows/unix)
  and re-verified: embedded copy == disk copy (modulo build stamp).

## v2.2.0 - 2026-12-28 (FORM CONTROLS NOW FULLY THEMED)

**Field report:** "every input field, checkbox, all form style not work,
UI theme not work at all" - forms showed raw browser defaults.

Root cause: the theme styled only CLASSED controls (.inp / .btn), but the
actual markup ships 157 inputs/selects/textareas with NO class at all,
and the base .btn / button.link rules were missing entirely (only their
:hover / variant rules existed). So every rebuild shipped, but there was
literally nothing in the file to change the look of bare form controls.

Fixes:
- new universal <style id="forms"> block: bare input/select/textarea
  (borders, focus ring, placeholder, hover, disabled, readonly), selects
  with custom chevron, custom checkboxes + radios (appearance:none with
  -webkit-/-moz- fallbacks and a CSS tick), base button style and
  button.link style. Conservative CSS only (no @layer/:is/:where/oklch)
  so it works on older Chrome/Edge too. Class rules (.inp, .btn.blue,
  ...) still win on top of the base.
- visible BUILD STAMP: the top bar, login screen and About panel now
  show the exact build time (YYYY-MM-DD HH:MM); embed_console.py fills
  it at build time - you can SEE every rebuild land.
- verified in a real browser: inputs 9px radius + themed borders + focus
  ring, custom checkbox tick renders, buttons themed, zero JS errors on
  all panels; full smoke 102 passed / 0 failed.

## v2.2.0 - 2026-12-28 (WINDOWS BUILD FIX - WinError 10054)

**Field report:** Windows build died in the smoke test right after the
autostart checks: "ConnectionResetError: WinError 10054 - an existing
connection was forcibly closed by the remote host".

Root cause: the hub answered role-rejected POSTs (e.g. a viewer calling
/api/autostart) WITHOUT reading the request body first, then closed the
HTTP/1.1 keep-alive socket. Windows turns a socket close with unread
inbound data into an RST, which can land mid-response on the client as
WinError 10054 - a flaky race (earlier identical 403s passed).

Fixes:
- hub: every JSON API POST/PUT now drains the full request body at
  dispatch time (_drain) before any handler runs - no response is ever
  written while inbound bytes remain unread; oversized bodies are
  swallowed before the error response too. This also protects browser
  keep-alive sessions from the same corruption.
- smoke client: one automatic retry on ConnectionResetError after 0.6 s
  (reports "N retries" in the summary line).
- verified: 60x rapid viewer-POST /autostart -> 60x clean 403, zero
  resets; full smoke 102 passed / 0 failed / 0 retries; all 32 console
  views render with zero JS errors.

## v2.2.0 - 2026-12-28 (UI REDESIGN + WORKFORCE MODULES LIVE)

**Field report:** "input form ui show very bad no design, guide show old
view guide, zkbiotime all feature missing in AdvAttend, no work at all."

- Forms, buttons and tables redesigned: taller inputs with focus rings,
  label-over-field layout (.frow grid cards), polished buttons, uppercase
  table headers with row hover - consistent across every view.
- The 9 "Sample screen" stubs are now REAL modules backed by the hub:
  Shift roster (live shift assignment), Overtime (new /api/report/ot -
  monthly OT hours per employee computed from punches), Leave management
  (new leaves table + apply/approve/reject), Comp-off ledger, Punch
  correction (propose -> admin approve -> punch inserted), Late & early
  rules (live settings editor), Remote check-in (trusted punch pipeline),
  Visitor passes (new visitors table + check-in/out), Device approval
  (enable/disable, nothing feeds punches before approval).
- Sidebar de-placeholderd: "Modules (planned)" -> Modules (Access Control
  -> Device Commands, Visitor Passes live; Payroll/Meeting/MTD moved to
  the module map as roadmap v2.3), "Sample screens (planned)" ->
  Workforce; Device approval added.
- Guide rebuilt: 12 fresh v2.2.0 screenshots captured from the real
  console replace the old v1.0.0 images, new sections for devices,
  workforce modules, visitors and rules; docs/user-guide.html
  regenerated from the same screenshots.
- Module map panel rewritten honestly (live vs roadmap v2.3).

## v2.2.0 - 2026-12-27 (BIOTIME-STRUCTURE + REBRAND)

**Field report:** "give me full source Brand Name AdvAttendence change
to AdvAttend - Bit Dream IT - Innovative IT Solution, all feature
option clone https://zkbiotime.xmzkteco.com - get structure view."

### Rebrand
- AdvAttend -> **AdvAttend** everywhere: console, tray, service,
  installers (AdvAttend-Setup-v2.2.0.exe / AdvAttend-v2.2.0.deb), data
  dir (~/.advattend, auto-migrated from ~/.advattend), API headers
  (X-AdvAttend-Token / X-AdvAttend-Signature), docs and source files.
- Brand line: **Bit Dream IT - Innovative IT Solution** on the login,
  the console chrome and the About screen.

### ZKBioTime 9 structure adopted (top menus + submenus)
- PERSONNEL: Employee, Organization (Department / Position / Area -
  new org_units CRUD, seeded from existing persons).
- DEVICE: Devices, Device Command (time / restart / sync-users,
  real execution on pull devices), Device Log (event history).
- ATTENDANCE: Workbench (setup-steps wizard), Rule, Shift, Schedule
  Assignment, Approvals (punch-correction workflow: propose -> approve
  -> punch lands, everything audited).
- REPORT: Transaction Report, Daily / Weekly / Monthly / Summary,
  NEW: Late-in/Early-out, Absent, Overtime, Manual Punch.
- MODULES (planned, shown transparently): Access Control, Payroll,
  Visitor, Meeting, MTD.
- SYSTEM: Users, Settings, Doctor, Hub Log, Guide, About.
- The middleware (multiple devices <=> AdvAttend <=> website,
  offline outbox) stays exactly as in v2.1.0.

og

## v2.1.0 - 2026-12-27 (THE WORLD-CLASS MIDDLEWARE RELEASE)

**Field report:** "update feature and ui professional world class
attendance middleware Multiple Device <=> AdvAttend <=> Website
http/s or offline manage, improve, build.cmd it auto exe and deb
executable auto no needed dist other zip."

### New architecture: Multiple Device <=> AdvAttend <=> Website
- **Website relay (hub -> website, http/https):** every accepted punch
  is queued in a new SQLite `outbox` table and relayed to the website
  (POST, token header + Bearer + custom JSON headers). The website
  being offline NEVER loses a punch: retries with backoff
  (30s -> 1h cap, 10 tries then state=failed for one-click retry).
- **Users website -> hub:** periodic/manual pull of a JSON user list
  (user_id / name / card_no / department) - upsert only, nothing
  deleted (the devicesync.py rule).
- **Users hub -> website:** device-discovered persons are POSTed to
  the website's new-user URL.
- **Devices -> hub -> website user sync:** pull-mode devices now
  register unknown device users as persons and write hub persons to
  the device (write_user), bounded per tick.
- New APIs: /api/website (GET/POST), /api/website/test,
  /api/website/users-pull, /api/outbox, /api/outbox/flush,
  /api/outbox/retry. Health + dashboard + doctor carry relay status.
- `tool/devicesync.py` ships in the tree (standalone bridge, pyzk
  based) for setups that prefer a separate process.

### New world-class UI (theme-demo adopted as THE ONE UI)
Desktop-app chrome (logo bar, hub-online pill, live clock, role pill,
Sign out), menu bar, 3 themes (navy / emerald / midnight), Ctrl+K
quick-search palette - the exact design of the uploaded theme-demo.html
with the demo shim removed and every screen wired to the real API.
- **Live sync screen (new):** REAL middleware events (sync log,
  devices online, outbox counters) instead of simulated ones.
- **Sync screen:** new Website relay card (URL / token / users URLs /
  headers / interval / batch, enable, test, pull users now) + the
  Outbox card (offline queue: flush now, retry failed, live counts).
- Feature catalogue + Roadmap (planned) screens kept as designed.

### Build: two executables, zero zips
`build.cmd` now auto-produces exactly TWO installers - nothing else:
`dist/AdvAttend-Setup-v2.1.0.exe` (NSIS if installed, else the
shipped 7-Zip SFX module) and `dist/AdvAttend-v2.1.0.deb`, plus
SHA256SUMS. The portable/dev zips are gone.
Also: the hub version now comes from ONE source (VERSION.txt at the
tree root) - console, tray and Setup EXE names all match.

## v2.0.2 - 2026-12-27 (REBUILT FROM ZERO ON THE ADVPRINT PATTERN)

**Field report:** "the self-installing Windows EXE not install ... this
system cannot find the file specified. why not full copy structure from
AdvPrint - clear all, rebuild from zero, simpler AdvPrint pattern."

### Root cause of the broken Setup EXE (proven from the 7-Zip SDK source)
`SfxSetup.cpp` line 346: the SFX module **always prepends `.\` to
RunProgram** (`dirPrefix` defaults to `".\"`). The old config
`RunProgram="cmd /c install\setup-run.bat"` therefore executed
`.\cmd /c install\setup-run.bat` - and `cmd.exe` is NOT inside the
extraction folder, so Windows answered **"The system cannot find the
file specified."** The SDK's own sample works because it launches a
bare exe that IS in the extraction folder.

### The fix
- The SFX payload root now carries `setup-run.bat` and the config runs
  it bare: `RunProgram="setup-run.bat"` (found in the extraction folder
  by the CreateProcess app-dir search - same shape as the SDK sample).
  The bat self-locates via `%~dp0` and hands over to
  `install\install-windows.bat setup`.
- The NSIS route (the AdvPrint Setup EXE pattern) is primary:
  `installer\setup.nsi`, built by `makensis` or by
  `python scripts/build-all.py` on the hub PC.

### Rebuilt from zero on the AdvPrint pattern (extension skipped)
- `tool/windows/hub/` + `tool/unix/hub/` - two byte-identical hub
  copies (synced by the build).
- `scripts/embed_console.py` - the console is EMBEDDED into the hub as
  `CONSOLE_HTML_B64` (AdvPrint mega-string pattern); the hub serves the
  embedded copy first, disk file = dev fallback.
- `installer/setup.nsi` + `installer/stage` - NSIS Setup EXE (AdvPrint
  pattern): installs to `%LOCALAPPDATA%\Programs\AdvAttend`,
  Start-at-logon + Start Menu shortcuts, starts the hub, opens the
  console, uninstaller included. No admin rights.
- `scripts/build-all.py` - ONE command, 8 simple steps: sync -> embed ->
  compile -> live smoke -> portable + dev zips -> Setup EXE (NSIS, or
  the fixed 7-Zip SFX anywhere else) -> .deb -> SHA256SUMS.
- Linux/Unix: `install/install-unix.sh` (one-click setup,
  `advattend setup` from the .deb).

## v2.0.1 - 2026-12-27
Setup EXE moved from iexpress (silent rc=1 in the field) to a 7-Zip SFX
build; .deb + install-unix.sh added. Superseded by v2.0.2 (SFX launcher
bug above).

## v2.0.0 - 2026-12-27
First consolidated release: one hub (`tool/advattend.py`), ONE UI
(`console.html` at /ui), bundled Python 3.11 runtime, Windows
installers, .deb, doctor self-check.
