# AdvAttend - changelog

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
