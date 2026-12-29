#!/usr/bin/env python3
"""Regenerate docs/user-guide.html from the fresh v2.2.5 screenshots.
Responsive single-file guide (AdvAttend - Bit Dream IT)."""
import base64
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "docs", "shots")
ORDER = ["start", "login", "dashboard", "devices", "users", "attendance",
         "shifts", "leaves", "visitors", "rules", "sync", "settings"]


_SHOT_MAP = {"start": "01-login.jpg", "login": "01-login.jpg",
             "dashboard": "02-dashboard.jpg",
             "devices": "07-device-control.jpg",
             "users": "04-employees.jpg", "attendance": "09-device-log.jpg",
             "shifts": "10-shifts.jpg", "leaves": "12-approvals.jpg",
             "visitors": "03-workbench.jpg", "rules": "16-settings.jpg",
             "sync": "14-sync-relay.jpg", "settings": "16-settings.jpg"}

def b64(name):
    # v2.2.5: shots live under numbered names in docs/shots
    p = os.path.join(SHOTS, _SHOT_MAP.get(name, name))
    if not os.path.exists(p):
        p = os.path.join(SHOTS, name + ".jpg")
    return base64.b64encode(open(p, "rb").read()).decode("ascii")


SECTIONS = [
    ("1. Start the hub", "start",
     "Double-click <code>run_hub.bat</code> on Windows (or run "
     "<code>python tool/windows/hub/advattend.py serve</code>). The hub "
     "listens on port <b>9236</b>; the console opens at "
     "<code>http://127.0.0.1:9236/ui</code> - open it in any modern browser, "
     "on the hub PC or from any phone / laptop on the LAN."),
    ("2. Sign in", "login",
     "First-run accounts: <b>admin / admin123</b>, <b>operator / "
     "operator123</b>, <b>viewer / viewer123</b>. Admin manages everything, "
     "operator manages people, devices and punches, viewer is read-only. "
     "Change the passwords in Settings right after the first login."),
    ("3. Dashboard", "dashboard",
     "Live overview: present / absent / half-day counters per day, "
     "present-by-category bars, the 7-day punch trend, device status, a "
     "to-do panel (approvals + commands + outbox) and a live punch feed. "
     "The date picker browses any past day."),
    ("3b. Connect from your phone - QR + token pass (new in v2.2.5)",
     "20-pair-mobile.jpg",
     "Open the console on the PC, Dashboard card <b>Connect from mobile</b>: "
     "it shows the hub address on your network and a QR code. Tap <b>Pass "
     "token to my phone</b> - a 6-character, single-use pass (10 minutes) "
     "appears and the QR becomes the pass QR. Scan it with the phone camera "
     "and tap <b>Connect to this hub</b>: the console opens on the phone "
     "already logged in as admin - no password typing. From any PC on the "
     "same network just open <code>http://&lt;pc-ip&gt;:9236/ui</code>. "
     "Optionally restrict the console to specific IPs in Settings &gt; "
     "Access from the network (empty = everyone)."),
    ("4. Add your ZKTeco devices", "devices",
     "<b>Pull mode</b> (most common): click <b>Add device</b>, enter the "
     "device IP, port <b>4370</b> and its comm key - the hub polls it every "
     "few seconds, reads punches and syncs time. <b>Push mode</b> devices "
     "appear in the connection queue and wait in <b>Device approval</b>. "
     "<b>Simulator</b> devices generate demo punches so you can explore "
     "everything without hardware. Devices added disabled stay in Device "
     "approval until an admin approves them - nothing feeds punches before "
     "approval."),
    ("5. Personnel", "users",
     "Employees (name, user ID, category, department, designation, phone, "
     "email, card number) in <b>Employee</b>; departments, designations and "
     "categories in <b>Organization</b>. CSV import fills the whole roster "
     "at once; export works any time. Categories colour-code the dashboard."),
    ("6. Shifts, roster &amp; rules", "shifts",
     "Create shifts (start / end / grace / early-out / half-day / work "
     "hours / cross-midnight / colour) in <b>Shift &amp; Holiday</b>, assign "
     "them per employee in the <b>Shift roster</b>, add holidays, and tune "
     "the global <b>Late &amp; early rules</b>: grace, late flag, overtime "
     "threshold, auto-absent and weekend days. A shift assignment always "
     "wins over the global rule."),
    ("7. Attendance &amp; reports", "attendance",
     "<b>Transaction Report</b> is the raw punch log with person / device / "
     "day filters. The Report group adds <b>Summary Reports</b> (per-day "
     "matrix), <b>Late-in / Early-out</b>, <b>Absent</b>, <b>Overtime</b> "
     "(monthly OT hours per employee) and <b>Manual Punch</b>. Everything "
     "exports to CSV."),
    ("8. Workforce modules", "leaves",
     "<b>Leave management</b> (Annual / Sick / Casual / Comp-off / Unpaid / "
     "Maternity - apply, approve, track), <b>Comp-off</b> for holiday duty, "
     "<b>Punch correction</b> (operator proposes, admin approves, the punch "
     "enters attendance), <b>Overtime</b> summary, <b>Remote check-in</b> "
     "from the console, <b>Visitor passes</b> with pass numbers and "
     "check-out, and <b>Device approval</b> for newly added devices."),
    ("9. Visitor passes", "visitors",
     "Register guests at reception (name, organization, phone, ID, host, "
     "purpose, pass number), keep them on the inside list and check them "
     "out when they leave. Full visitor ledger stays searchable."),
    ("10. Late &amp; early rules", "rules",
     "The global rules engine: late grace, late flag threshold, early-out "
     "grace and flag, overtime threshold, half-day limit, auto-absent and "
     "the weekend days. Saves apply to every future calculation "
     "immediately - no restart needed."),
    ("11. Connect any software", "sync",
     "The middleware side: give your website / HR software the punch "
     "receiver URL and a secret token, and <b>website relay</b> pushes "
     "every punch - with an offline outbox that retries with backoff. Pull "
     "your user list from the website on an interval, let the hub POST new "
     "device users to you, and use API keys / webhooks for machine-to-"
     "machine access."),
    ("12. Settings &amp; safety", "settings",
     "Change passwords, pick the theme, set the LAN binding, manage auth "
     "users and the auto-start at login. The SQLite database lives in the "
     "data folder shown in the bottom bar - copy it any time for a backup. "
     "The About tab runs a full self-check (Diagnostics)."),
    ("13. Build from source", None,
     "The whole product builds from the source folder: run "
     "<code>build.cmd</code> on Windows (install NSIS once: "
     "<code>winget install NSIS.NSIS</code>) and you get "
     "<code>AdvAttend-Setup-v2.2.5.exe</code>, "
     "<code>AdvAttend-v2.2.5.deb</code> and SHA256 checksums in "
     "<code>dist\\</code>. Linux/macOS: <code>sh build.sh</code>. See "
     "<code>docs/BUILD-WINDOWS.md</code>."),
]

cards = []
for i, (title, shot, text) in enumerate(SECTIONS):
    img = ('<img src="data:image/jpeg;base64,%s" alt="%s" loading="lazy">'
           % (b64(shot), shot)) if shot else ""
    cards.append(
        '<section class="card"><h2>%s</h2><p>%s</p>%s</section>'
        % (title, text, img))

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AdvAttend v2.2.5 - User Guide - Bit Dream IT</title>
<style>
:root{--ink:#0e1729;--muted:#64748b;--blue:#1d4ed8;--line:#e2e8f0;
--bg:#f4f6fa;--panel:#fff}
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',system-ui,-apple-system,Arial,sans-serif;
background:var(--bg);color:var(--ink);line-height:1.6}
header{background:linear-gradient(135deg,#1e3a8a,#1d4ed8);color:#fff;
padding:clamp(28px,6vw,56px) clamp(16px,5vw,48px)}
header h1{margin:0;font-size:clamp(1.6rem,4vw,2.4rem);letter-spacing:-.02em}
header p{margin:8px 0 0;opacity:.85;font-size:clamp(.85rem,2vw,1rem)}
main{max-width:900px;margin:0 auto;padding:clamp(16px,4vw,36px)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;
padding:clamp(16px,3vw,26px);margin-bottom:18px;box-shadow:0 1px 2px rgba(16,24,40,.06)}
.card h2{margin:0 0 8px;font-size:clamp(1.05rem,2.6vw,1.3rem);color:var(--blue)}
.card p{margin:0 0 12px;font-size:14.5px;color:#334155}
.card img{max-width:100%;height:auto;border:1px solid var(--line);
border-radius:10px;display:block}
code{background:#eef2f8;border:1px solid var(--line);border-radius:6px;
padding:1px 6px;font-size:.85em;font-family:Consolas,monospace}
b{color:var(--ink)}
footer{text-align:center;color:var(--muted);font-size:12.5px;
padding:20px 12px 34px}
@media (max-width:640px){body{font-size:15px}.card{border-radius:12px}}
</style>
</head>
<body>
<header>
<h1>AdvAttend v2.2.5 - User Guide</h1>
<p>Biometric attendance hub &middot; Bit Dream IT - Innovative IT Solution</p>
</header>
<main>
@@CARDS@@
</main>
<footer>AdvAttend v2.2.5 &middot; console: http://127.0.0.1:9236/ui &middot;
Bit Dream IT - Innovative IT Solution</footer>
</body>
</html>
""".replace("@@CARDS@@", "\n".join(cards))

out = os.path.join(ROOT, "docs", "user-guide.html")
open(out, "w", encoding="utf-8", newline="").write(html)
print("[OK] docs/user-guide.html regenerated: %.1f MB, %d sections"
      % (os.path.getsize(out) / 2**20, len(SECTIONS)))
