# AdvAttend - changelog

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
