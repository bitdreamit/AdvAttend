#!/usr/bin/env python3
"""AdvAttend v2.2.5 - build the complete A-Z setup guide (self-contained
HTML with embedded real screenshots). Ships in the package; run from the
tree root:  python3 scripts/make_setup_guide.py
Outputs: docs/setup-guide.html"""
import base64
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "docs", "shots")
OUT = os.path.join(ROOT, "docs", "setup-guide.html")
VERSION = open(os.path.join(ROOT, "VERSION.txt"), encoding="utf-8").read().strip()


def img(name, caption="", alt=""):
    p = os.path.join(SHOTS, name + ".jpg")
    b64 = base64.b64encode(open(p, "rb").read()).decode("ascii")
    cap = ("<figcaption>" + caption + "</figcaption>") if caption else ""
    return ("<figure class='shot'><img alt='" + (alt or name)
            + "' src='data:image/jpeg;base64," + b64 + "'>" + cap
            + "</figure>")


def step(n, title, body):
    return ("<div class='step'><div class='sn'>" + str(n) + "</div>"
            "<div class='sb'><h4>" + title + "</h4>" + body + "</div></div>")


def tip(txt):
    return "<div class='tip'><b>Tip</b> " + txt + "</div>"


def warn(txt):
    return "<div class='warn'><b>Important</b> " + txt + "</div>"


def ok(txt):
    return "<div class='ok'><b>Done when</b> " + txt + "</div>"


def code(txt):
    import html as H
    return "<pre class='code'>" + H.escape(txt) + "</pre>"


def tbl(head, rows):
    h = "".join("<th>" + c + "</th>" for c in head)
    b = "".join("<tr>" + "".join("<td>" + c + "</td>" for c in r) + "</tr>"
                for r in rows)
    return "<table class='doc'><thead><tr>" + h + "</tr></thead><tbody>" + b + "</tbody></table>"


CSS = """
:root{--navy:#0e1a3d;--navy2:#122455;--blue:#1d4ed8;--blue2:#2457c5;
--bg:#f4f6fa;--panel:#fff;--ink:#0e1729;--ink2:#4a5568;--line:#e2e8f0;
--ok:#15803d;--okbg:#ecfdf3;--warn:#b45309;--warnbg:#fffbeb;
--err:#b91c1c;--errbg:#fef2f2;--tbg:#eef2f8}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;
background:var(--bg);color:var(--ink);line-height:1.62;font-size:15.5px}
.wrap{max-width:960px;margin:0 auto;padding:0 22px 90px}
header.hero{background:linear-gradient(165deg,#0b1633,#122455 55%,#1d4ed8);
color:#fff;padding:54px 30px 44px;border-bottom:4px solid #2457c5}
.hero .wrap{padding-bottom:0}
.badge{display:inline-block;background:rgba(255,255,255,.14);border:1px solid
rgba(255,255,255,.3);border-radius:999px;padding:3px 14px;font-size:12.5px;
font-weight:600;letter-spacing:.4px;margin-right:6px}
h1{font-size:34px;margin:14px 0 8px;line-height:1.2}
.hero p{color:#c7d4f0;margin:6px 0 0;max-width:720px}
h2{font-size:24px;margin:52px 0 6px;padding-top:18px;border-top:1px solid var(--line)}
h2 .pt{color:var(--blue);font-weight:800}
h3{font-size:18px;margin:30px 0 8px}
h4{margin:2px 0 6px;font-size:15.5px}
p{margin:9px 0;color:var(--ink)}
p.lead{font-size:16.5px;color:var(--ink2)}
.step{display:flex;gap:14px;margin:16px 0;align-items:flex-start}
.sn{flex:0 0 34px;height:34px;border-radius:10px;background:var(--blue);
color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;
font-size:16px;box-shadow:0 2px 8px rgba(29,78,216,.35);margin-top:2px}
.sb{flex:1;background:var(--panel);border:1px solid var(--line);
border-radius:12px;padding:14px 18px;box-shadow:0 1px 4px rgba(16,24,40,.06)}
figure.shot{margin:16px 0;background:#0e1a3d;border-radius:12px;padding:8px;
box-shadow:0 6px 22px rgba(16,24,40,.14)}
figure.shot img{width:100%;display:block;border-radius:7px}
figcaption{color:#9fb2d8;font-size:12.5px;padding:9px 6px 3px;text-align:center}
.tip,.warn,.okbox{border-radius:10px;padding:11px 15px;margin:13px 0;font-size:14.5px}
.tip{background:#eff6ff;border:1px solid #bfd8fb;color:#1e40af}
.warn{background:var(--warnbg);border:1px solid #fde68a;color:var(--warn)}
.ok{background:var(--okbg);border:1px solid #bbf7d0;color:var(--ok)}
pre.code{background:#0b1633;color:#d9e4ff;border-radius:10px;padding:15px 17px;
font:13px/1.65 'Cascadia Mono',Consolas,monospace;overflow-x:auto;white-space:pre}
table.doc{width:100%;border-collapse:collapse;margin:14px 0;background:var(--panel);
border-radius:10px;overflow:hidden;box-shadow:0 1px 4px rgba(16,24,40,.07);
font-size:14px}
table.doc th{background:var(--tbg);text-align:left;padding:9px 12px;font-size:12.5px;
letter-spacing:.4px;text-transform:uppercase;color:var(--ink2)}
table.doc td{border-top:1px solid var(--line);padding:9px 12px;vertical-align:top}
.toc{background:var(--panel);border:1px solid var(--line);border-radius:14px;
padding:20px 26px;margin:26px 0;box-shadow:0 1px 6px rgba(16,24,40,.08)}
.toc a{color:var(--blue);text-decoration:none}
.toc a:hover{text-decoration:underline}
.toc ol{margin:8px 0 4px;padding-left:22px}
.flow{display:flex;gap:10px;align-items:stretch;justify-content:center;
flex-wrap:wrap;margin:18px 0}
.flow .fbox2{background:var(--panel);border:1.5px solid var(--line);
border-top:4px solid var(--blue);border-radius:12px;padding:16px 22px;
text-align:center;min-width:180px;box-shadow:0 1px 6px rgba(16,24,40,.08)}
.flow .fbox2 b{display:block;font-size:15px}
.flow .fbox2 span{color:var(--ink2);font-size:13px}
.flow .arrow{align-self:center;color:var(--blue);font-size:24px;font-weight:800}
.kbd{background:#e8edf5;border:1px solid #cbd5e1;border-bottom-width:2px;
border-radius:6px;padding:1px 7px;font:12.5px Consolas,monospace;color:var(--ink)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:760px){.grid2{grid-template-columns:1fr}}
footer{background:var(--navy);color:#8fa3cc;text-align:center;
padding:26px;font-size:13px;margin-top:60px}
.small{color:var(--ink2);font-size:13.5px}
mark{background:#fff3c4;padding:0 3px;border-radius:3px}
"""

H = []
A = H.append

# ================= HEADER =================
A("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
  "<meta name='viewport' content='width=device-width,initial-scale=1'>"
  "<title>AdvAttend " + VERSION + " - The Complete A-Z Setup Guide</title>"
  "<style>" + CSS + "</style></head><body>")

A("<header class='hero'><div class='wrap'>"
  "<span class='badge'>VERSION " + VERSION + "</span>"
  "<span class='badge'>WINDOWS &middot; LINUX &middot; MACOS</span>"
  "<span class='badge'>ZKTECO DEVICES</span>"
  "<h1>AdvAttend &mdash; The Complete A&ndash;Z Setup Guide</h1>"
  "<p><b>Install &rarr; upgrade &rarr; connect devices &rarr; connect the API &rarr; daily use.</b> "
  "Written for everyone &mdash; no technical knowledge needed. Every step is "
  "numbered, every screen shown with a real screenshot, nothing left out.</p>"
  "<p class='small' style='color:#9fb2d8'>Bit Dream IT &mdash; Innovative IT Solution &middot; "
  "MIT license &middot; keeps working offline</p>"
  "</div></header>")

A("<div class='wrap'>")

# ================= TOC =================
A("<div class='toc'><b style='font-size:16px'>Contents</b><ol>"
  "<li><a href='#p1'>Before you start &mdash; what AdvAttend is, what you need</a></li>"
  "<li><a href='#p2'>Install on Windows &mdash; every click</a></li>"
  "<li><a href='#p3'>Upgrade from an older version &mdash; without uninstalling</a></li>"
  "<li><a href='#p4'>Install on Linux / macOS</a></li>"
  "<li><a href='#p5'>First login &amp; change the passwords</a></li>"
  "<li><a href='#p6'>Add your people (employees &amp; departments)</a></li>"
  "<li><a href='#p7'>Devices A&ndash;Z: simulators, PULL devices, PUSH (ADMS) devices</a></li>"
  "<li><a href='#p8'>API connect A&ndash;Z: receive punches from any other server</a></li>"
  "<li><a href='#p9'>Connect from your phone &mdash; QR + token pass (new in v2.2.5)</a></li>"
  "<li><a href='#p10'>Daily use: shifts, planner, approvals, reports</a></li>"
  "<li><a href='#p11'>Backup, reset password &amp; troubleshooting</a></li>"
  "</ol></div>")

# ================= PART 1 =================
A("<h2 id='p1'><span class='pt'>PART 1</span> &mdash; Before you start</h2>")
A("<p class='lead'>AdvAttend is a <b>self-hosted attendance hub</b>. It sits on your own computer, "
  "collects every punch (clock-in / clock-out) from your ZKTeco devices, applies your shift rules, "
  "and gives you reports, approvals and a website relay &mdash; with nothing sent to any cloud.</p>")
A("<div class='flow'>"
  "<div class='fbox2'><b>ZKTeco devices</b><span>fingerprint / face / card<br>IN gate + OUT gate</span></div>"
  "<div class='arrow'>&harr;</div>"
  "<div class='fbox2' style='border-top-color:#15803d'><b>AdvAttend (this PC)</b><span>the hub &mdash; stores, applies<br>rules, reports, relays</span></div>"
  "<div class='arrow'>&harr;</div>"
  "<div class='fbox2' style='border-top-color:#6a46db'><b>Any software</b><span>your website / ERP / payroll<br>via the built-in API</span></div>"
  "</div>")
A("<h3>What you need (checklist)</h3>")
A(tbl(["You need", "Where to get it", "Cost"],
      [["A Windows PC (Windows 10/11) or a Mac/Linux machine", "The one you already have", "Free"],
       ["AdvAttend package (zip or Setup EXE)", "From Bit Dream IT", "Free"],
       ["Nothing else &mdash; the Setup bundles its own Python runtime", "Included in the package", "Free"],
       ["Optional: ZKTeco fingerprint/face device(s)", "Any ZKTeco Push/Pull-capable model", "Your choice"],
       ["Optional: your website/ERP to receive punches", "Already yours", "Free"]]))
A(tip("AdvAttend works completely offline. The optional connections (devices on your LAN, "
      "your own website) use your local network only."))

# ================= PART 2 =================
A("<h2 id='p2'><span class='pt'>PART 2</span> &mdash; Install on Windows (every click)</h2>")
A("<p class='lead'>Two ways. Use <b>Way A</b> if you got a Setup EXE, <b>Way B</b> if you got a zip. "
  "Both install the same thing; Way A looks nicer.</p>")

A("<h3>Way A &mdash; Setup EXE (recommended)</h3>")
A(step(1, "Find the installer",
       "<p>Look for <code>AdvAttend-Setup-v" + VERSION + ".exe</code> in your Downloads folder.</p>"))
A(step(2, "Double-click it",
       "<p>Click <b>Next</b> on the license page, keep the suggested install location "
       "(<code>%LocalAppData%\\Programs\\AdvAttend</code>), click <b>Install</b>, then <b>Finish</b>. "
       "If Windows shows the blue question &ldquo;Do you want to allow this app to make changes?&rdquo; "
       "click <b>Yes</b> &mdash; the installer uses admin rights for one job only: closing the old "
       "AdvAttend safely so its files are free (normal user accounts install exactly as before).</p>"))
A(step(3, "Wait for the automatic finish",
       "<p>The installer silently: stops any old AdvAttend &rarr; backs up your data &rarr; installs "
       "&rarr; registers auto-start &rarr; starts the hub &rarr; opens the console in your browser. "
       "A small window shows each <code>[OK]</code> line as it goes.</p>"))
A(ok("the AdvAttend console opens in your browser and the login box below appears."))

A("<h3>Way B &mdash; the zip (portable)</h3>")
A(step(1, "Unzip",
       "<p>Right-click <code>AdvAttend-" + VERSION + "-source.zip</code> &rarr; <b>Extract all</b> &rarr; "
       "Extract. You get a folder (for example <code>AdvAttend-" + VERSION + "</code>).</p>"))
A(step(2, "Run the one-click installer",
       "<p>Open the folder, then open the <code>install</code> folder and double-click "
       "<span class='kbd'>install-windows.bat</span>. A black window appears, prints "
       "<code>[OK]</code> lines, and starts AdvAttend. When it asks "
       "<i>&ldquo;Open the console now?&rdquo;</i> type <b>Y</b> and press Enter.</p>"))
A(step(3, "What happens automatically",
       "<p>Auto-run at every logon (as a Startup app named &ldquo;AdvAttend&rdquo; &mdash; visible in "
       "Task Manager &rarr; Startup apps), Start&nbsp;Menu shortcut, an <b>AdvAttend tray icon</b> near "
       "the clock. Double-click the tray icon to open the console; right-click it for "
       "Open Console / Restart hub / Start at logon / Exit.</p>"))
A(warn("If Windows Defender SmartScreen shows &ldquo;Windows protected your PC&rdquo;: click "
       "<b>More info</b> &rarr; <b>Run anyway</b>. The package is open-source Python you can read."))

A("<h3>Meet the console</h3>")
A(img("01-login", "The login screen. First time: username <b>admin</b>, password <b>admin123</b>.",
      "login screen"))
A(img("02-dashboard", "The dashboard &mdash; present/absent counters, per-category presence, "
      "last-7-days chart, device status and the To-Do list.", "dashboard"))

# ================= PART 3 =================
A("<h2 id='p3'><span class='pt'>PART 3</span> &mdash; Upgrade from an older version (v" + VERSION + " fix)</h2>")
A("<p class='lead'>In versions before v" + VERSION + " an upgrade could be interrupted by a "
  "<i>&ldquo;Error opening file for writing&hellip; runtime_bz2.pyd&rdquo;</i> window &mdash; the old "
  "AdvAttend was still running, so Windows kept its files locked. <b>From v" + VERSION +
  " that cannot happen anymore.</b> The new rule is:</p>")
A("<div class='ok'><b>Never uninstall first.</b> Just run the new Setup over the old version &mdash; "
  "it stops the old one safely (even a copy that was started &ldquo;as Administrator&rdquo;), keeps every "
  "employee, punch, report and password, and upgrades in place.</div>")
A(step(1, "Run the new Setup EXE (or install-windows.bat) directly",
       "<p>Do not open the old uninstaller. Do not delete the old folder. Just double-click the "
       "new installer exactly like a first install. If Windows asks &ldquo;Do you want to allow this "
       "app to make changes?&rdquo; click <b>Yes</b>.</p>"))
A(step(2, "Watch the safe-upgrade lines",
       "<p>The window shows the v" + VERSION + " upgrade sequence &mdash; this is what you should see:</p>"
       + code("[OK] Previous version found: AdvAttend v2.2.2 -\n"
              "     upgrading IN PLACE, all attendance data is KEPT\n"
              "[OK] Safety copy of your data saved to C:\\Users\\you\\.advattend\\upgrade-backup\n"
              "[OK] Previous version stopped - every file is free for the new install\n"
              "[OK] Files installed\n[OK] Hub is running - health check passed")
       + "<p>The installer stops the old service, tray icon, hub window, every copy started by "
       "install-windows.bat (even renamed pythonw ones) <i>and</i> anything listening on port 9236, "
       "removes the old program files, then installs the new ones &mdash; so no file can be locked "
       "and the install cannot be interrupted halfway. Your data folder "
       "<code>%USERPROFILE%\\.advattend</code> is never touched.</p>"))
A(step(3, "If a file is still locked, Setup now asks instead of failing",
       "<p>On a rare day something exotic still holds a file. v" + VERSION + " then shows a "
       "<b>friendly window with exact instructions</b> &mdash; not the old Abort/Retry/Ignore error:</p>"
       + code("AdvAttend is still running, so Windows keeps its files locked.\n\n"
              "What to do:\n"
              "   1. Click CANCEL below.\n"
              "   2. Look near the CLOCK (bottom-right corner). If you see the\n"
              "      AdvAttend icon, right-click it and choose Exit.\n"
              "      (Or simply restart the PC and run this Setup again.)\n"
              "   3. Run this Setup once more - it will now finish in one go.")
       + "<p>Follow the three lines, click <b>Retry</b> (or run Setup again) and the upgrade "
       "finishes in one go. Nothing is half-installed &mdash; the old version keeps working until "
       "the new files are fully in place.</p>"))
A(step(4, "Confirm your data survived",
       "<p>Open the console &mdash; your old employees, shifts, punches and reports are all there, "
       "and your existing password still works (the upgrade does not touch the database, which "
       "lives in <code>%USERPROFILE%\\.advattend</code>, outside the program folder).</p>"))
A("<h3>If something still blocks the upgrade (rare)</h3>")
A(tbl(["What you see", "What to do"],
      [["The friendly &ldquo;still running&rdquo; window appears",
        "Do what it says: tray icon (near the clock) &rarr; right-click &rarr; <b>Exit</b>, then "
        "Retry &mdash; or restart the PC and run Setup again"],
       ["It still fails",
        "Restart the PC (this frees every file lock) and run Setup &mdash; it will succeed"],
       ["You already uninstalled the old version by mistake",
        "No harm: your data is in <code>%USERPROFILE%\\.advattend</code> and is kept. "
        "Just install the new version &mdash; it picks the data up automatically"],
       ["A leftover folder <code>AdvAttend.old-...</code> exists",
        "It is a safely parked old copy. Delete it whenever you like &mdash; the new version never uses it"]]))
A(tip("The safety copy in <code>%USERPROFILE%\\.advattend\\upgrade-backup</code> is made on every "
      "upgrade automatically. You can delete old copies any time."))

# ================= PART 4 =================
A("<h2 id='p4'><span class='pt'>PART 4</span> &mdash; Install on Linux / macOS</h2>")
A(step(1, "Unzip the package anywhere",
       "<p>For example in your home folder:</p>" + code("unzip AdvAttend-" + VERSION + "-source.zip\ncd AdvAttend-" + VERSION + "")))
A(step(2, "Run the one-click setup",
       "<p>The only dependency is Python 3.9+ (already present on most systems):</p>"
       + code("sh install/install-unix.sh")
       + "<p>It stops any old hub, makes a safety copy of your data, registers auto-start "
       "(Linux desktop sessions), starts the hub in the background and health-checks it.</p>"))
A(step(3, "Open the console",
       "<p>The console prints its own address:</p>" + code("Console :  http://127.0.0.1:9236/ui\nLogin   :  admin / admin123   (first time)\nData    :  ~/.advattend/attendance.db\nLog     :  ~/.advattend/hub.log\nStop    :  pkill -f advattend.py serve")))
A(ok("the browser opens the console (or open <code>http://127.0.0.1:9236/ui</code> yourself)."))
A(tip("On a headless server (no desktop), skip auto-start and use systemd: "
      "<code>ExecStart=/usr/bin/python3 /path/tool/unix/hub/advattend.py serve</code>."))

# ================= PART 5 =================
A("<h2 id='p5'><span class='pt'>PART 5</span> &mdash; First login &amp; change the passwords</h2>")
A(step(1, "Open <code>http://127.0.0.1:9236/ui</code>",
       "<p>Three accounts exist on day one &mdash; they separate what people may see and do:</p>"
       + tbl(["Account", "Password", "May do"],
             [["admin", "admin123", "Everything: devices, people, shifts, settings, API keys"],
              ["operator", "operator123", "Daily work: devices, corrections, approvals, reports"],
              ["viewer", "viewer123", "Look only: reports, dashboards, nothing saved"]])))
A(step(2, "Log in as admin", "<p>Type <b>admin</b> / <b>admin123</b> &rarr; <b>Sign in</b>.</p>"))
A(step(3, "Change all three passwords NOW",
       "<p>Go to <b>Settings &rarr; Console accounts</b> &rarr; <b>Add account</b> (or edit). "
       "Give admin a strong password, and change the operator and viewer passwords too.</p>"))
A(img("16-settings", "Settings &mdash; theme, hub &amp; auto-run, attendance rules, console accounts, "
      "backup and the website relay.", "settings"))
A(warn("The passwords live only inside your hub. If the admin password is ever lost, see "
       "PART 11 for the one-line reset."))

# ================= PART 6 =================
A("<h2 id='p6'><span class='pt'>PART 6</span> &mdash; Add your people</h2>")
A(step(1, "Employee &rarr; Add employee",
       "<p>Fill the form: <b>User ID</b> (this is the number the device knows, e.g. <b>1001</b>), "
       "full name, category (Student / Teacher / Staff / Visitor &mdash; used by reports), department, "
       "contact fields. Save.</p>"))
A(img("05-employee-add", "The Add-user form &mdash; one row per person.", "add employee"))
A(step(2, "Departments / Organization",
       "<p>Open <b>Organization</b> to build your departments tree (e.g. School &rarr; Primary &rarr; "
       "Grade 3). Reports can be filtered by it.</p>"))
A(img("06-organization", "Organization tree &mdash; departments, groups, person counts.", "organization"))
A(step(3, "Categories",
       "<p>Categories are the colored groups used on the dashboard and reports. Add yours under "
       "Employee &rarr; Categories.</p>"))
A(img("04-employees", "Employee list &mdash; search, edit, delete, QR / PIN codes for manual punch.",
      "employee list"))
A(tip("Many people to add? Use <b>Employee &rarr; Import CSV</b> &mdash; a plain file with "
      "<code>user_id,name,category,department</code> rows."))

# ================= PART 7 =================
A("<h2 id='p7'><span class='pt'>PART 7</span> &mdash; Devices A&ndash;Z</h2>")
A("<p class='lead'>Three situations cover everyone: <b>(a)</b> no hardware yet &mdash; use the built-in "
  "simulators; <b>(b)</b> a normal ZKTeco device on your network &mdash; <b>PULL</b> mode, AdvAttend "
  "collects from it; <b>(c)</b> a ZKTeco device set to Push/ADMS &mdash; the device sends to AdvAttend "
  "by itself. Both real modes are equally supported; pick per device.</p>")

A("<h3>7a. No hardware yet &mdash; try it with simulators (2 minutes)</h3>")
A(step(1, "Enable the built-in simulators",
       "<p><b>Settings &rarr; Attendance rules</b> &rarr; tick <b>&ldquo;Run built-in simulator devices&rdquo;</b> "
       "&rarr; Save. The hub immediately creates test devices (Main Gate IN, Main Gate OUT, Academic Block) "
       "that generate punches automatically so you can explore every feature today.</p>"))
A(step(2, "Watch them work",
       "<p><b>Device Control</b> shows every device green &ldquo;online&rdquo;; <b>Device Log</b> lists the "
       "punches arriving; the dashboard counters move on their own.</p>"))
A(img("07-device-control", "Device Control &mdash; every device with mode, IP/SN, status and one-click actions.",
      "device control"))
A(ok("punches appear in Transaction Report within a minute &mdash; the whole pipeline works."))
A(tip("Turn the simulators off the day your real devices are connected (same switch)."))

A("<h3>7b. Connect a real device &mdash; PULL mode (hub collects from the device)</h3>")
A(step(1, "Give the device a fixed address on the device itself",
       "<p>On the device screen: <span class='kbd'>MENU</span> &rarr; <b>Comm.</b> &rarr; <b>Ethernet</b> &rarr; "
       "set <b>IP address</b> (e.g. <code>192.168.1.201</code>), <b>Subnet mask</b> <code>255.255.255.0</code>, "
       "<b>Gateway</b> your router (e.g. <code>192.168.1.1</code>). Press <span class='kbd'>ESC</span> to save. "
       "The device and the PC running AdvAttend must be on the <b>same network</b> (same router).</p>"))
A(step(2, "Test the address from your PC",
       "<p>Windows: press <span class='kbd'>Win</span>+<span class='kbd'>R</span>, type <span class='kbd'>cmd</span> "
       "Enter, then: <code>ping 192.168.1.201</code>. You must see <i>Reply from 192.168.1.201</i>. "
       "No reply = check the network cable / Wi-Fi / IP before continuing.</p>"))
A(step(3, "Add the device in AdvAttend",
       "<p><b>Device Control &rarr; Add device</b>. Fill exactly as below &rarr; <b>Save device</b>.</p>"))
A(img("08-device-add", "Add device &mdash; Name, Serial number, IP, Port 4370, Comm key 0, mode <b>pull</b>.",
      "add device dialog"))
A(tbl(["Field", "What to put", "Where the value comes from"],
      [["Name", "Any friendly name", "You &mdash; e.g. &ldquo;Main Gate IN&rdquo;"],
       ["Serial number", "The device SN", "On the device sticker, or MENU &rarr; System Info &rarr; Serial Number"],
       ["IP address", "The address you set in step 1", "The device screen (Comm. &rarr; Ethernet)"],
       ["Port", "4370", "The ZKTeco standard port &mdash; keep it"],
       ["Comm key", "0 (or the device key)", "Device MENU &rarr; Comm. &rarr; Security key, default 0"],
       ["Mode", "pull (hub polls device)", "Choose <b>pull</b> in this scenario"]]))
A(step(4, "Press <b>Test</b>",
       "<p>On the device row press <b>Test</b>. &ldquo;Online&rdquo; + version info = success. "
       "The hub then collects punches automatically every few seconds.</p>"))
A(ok("the row turns green <b>online</b> and new punches appear in <b>Transaction Report</b>."))
A(warn("Firewall pop-up on first connect? Click <b>Allow</b>. AdvAttend installs a firewall rule "
       "named &ldquo;AdvAttend&rdquo; automatically when possible."))

A("<h3>7c. Connect a real device &mdash; PUSH mode (ADMS: the device phones home)</h3>")
A("<p>Push mode is best when the device is behind a router you cannot configure, or you want "
  "punches pushed the moment they happen.</p>")
A(step(1, "Point the device at AdvAttend (on the device)",
       "<p>On the device screen: <span class='kbd'>MENU</span> &rarr; <b>Comm.</b> &rarr; <b>ADMS / Cloud Server</b> "
       "&rarr; set <b>Server address</b> = the IP of the PC running AdvAttend "
       "(find it: Windows <span class='kbd'>cmd</span> &rarr; <code>ipconfig</code> &rarr; IPv4 Address), "
       "<b>Server port</b> = <b>9236</b>, and leave the path as default. Press <span class='kbd'>ESC</span>. "
       "The device shows &ldquo;connecting&hellip;&rdquo; then <b>connected</b>.</p>"))
A(step(2, "The device appears in AdvAttend automatically",
       "<p>It shows up in <b>Device Control</b> and waits in <b>Approvals &rarr; Device approval</b> "
       "(a security feature: nothing pushes punches until you approve it). Open the sidebar "
       "<b>Workforce &rarr; Device approval</b> and press <b>Approve</b>.</p>"))
A(step(3, "Register your users on the device (or pull them from AdvAttend)",
       "<p>Enroll fingerprints/face on the device as usual with the matching User ID, or use "
       "<b>Device Command &rarr; user push</b> to send your AdvAttend people list to the device.</p>"))
A(img("09-device-log", "Device Log &mdash; every raw punch with device, direction and verify mode.",
      "device log"))
A(tbl(["Mode", "Who initiates", "Device setting", "AdvAttend setting"],
      [["PULL", "AdvAttend asks the device", "Fixed IP, port 4370", "Add device &rarr; mode <b>pull</b>"],
       ["PUSH (ADMS)", "The device sends by itself", "ADMS server = your PC IP, port <b>9236</b>", "Approve it in <b>Device approval</b>"]]))
A(tip("Mixed fleets are fine &mdash; some devices pull, others push, simulators for testing, "
      "all in one hub."))

# ================= PART 8 =================
A("<h2 id='p8'><span class='pt'>PART 8</span> &mdash; API connect A&ndash;Z (other software &harr; AdvAttend)</h2>")
A("<p class='lead'>AdvAttend has two API directions. <b>Incoming:</b> any other server/software "
  "(your website, ERP, payroll, an app) sends punches to AdvAttend. <b>Outgoing:</b> AdvAttend "
  "relays every punch to your website automatically. Everything is in the <b>Connect</b> tab.</p>")

A("<h3>8.1 Incoming &mdash; another server sends punches to AdvAttend</h3>")
A(step(1, "Open <b>Connect</b> &rarr; <b>API keys</b> &rarr; <b>Create key</b>",
       "<p>Give it a name (e.g. &ldquo;school-erp&rdquo;). AdvAttend answers a key like "
       "<code>advatt_3f9c...</code>. <b>Copy it now</b> &mdash; it is shown once. The key has "
       "<b>read,write</b> scopes by default.</p>"))
A(img("14-sync-relay", "The Connect tab &mdash; connection details, API keys, ready-made copy-paste templates.",
      "connect tab"))
A(step(2, "Send a punch from any software (copy-paste, change only the key)",
       "<p>Single punch &mdash; <b>curl</b> (macOS / Linux / Git Bash; on Windows, copy the "
       "ready-made template shown in the Connect tab &mdash; it is already correct for your shell):</p>"
       + code('curl -X POST http://127.0.0.1:9236/api/punch -H "X-API-Key: YOUR_API_KEY" '
              '-H "Content-Type: application/json" '
              '-d \'{"user_id":"1001","ts":"2026-12-29 08:32:00","punch":0,"device":"Main Gate"}\'')))
A("<p>The exact field contract:</p>")
A(tbl(["Field", "Meaning", "Notes"],
      [["<code>user_id</code>", "The employee ID", "Same ID as on the device / in Employees (aliases: <code>User_id</code>, <code>pin</code>)"],
       ["<code>ts</code>", "When it happened", "<code>2026-12-29 08:32:00</code> (aliases: <code>Time</code>, <code>time</code>, <code>timestamp</code>; ISO also accepted)",
        ], 
       ["<code>punch</code>", "0 = IN, 1 = OUT", "(aliases: <code>Status</code>, <code>Punch</code>)"],
       ["<code>device</code>", "Where", "Device name or SN (aliases: <code>serial</code>, <code>SN</code>); optional"]]))
A(step(3, "Send many punches at once (batch, up to 5000)",
       "<p>Wrap them in <code>records</code>:</p>"
       + code('curl -X POST http://127.0.0.1:9236/api/punch -H "X-API-Key: YOUR_API_KEY" '
              '-H "Content-Type: application/json" '
              '-d \'{"records":[{"user_id":"1001","ts":"2026-12-29 08:32:00","punch":0},'
              '{"user_id":"1002","ts":"2026-12-29 08:33:41","punch":0}]}\'' + "\n")
       + "<p>The answer tells you what was accepted:</p>"
       + code('{\n  "ok": true,\n  "accepted": 2,\n  "total": 2,\n'
              '  "records": [ { "user_id": "1001", "ts": "...", "punch": 0, "accepted": true },\n'
              '               { "user_id": "1002", "ts": "...", "punch": 0, "accepted": true } ]\n}')))
A("<p><b>Python</b> (no libraries needed):</p>"
  + code('import urllib.request, json\n'
         'req = urllib.request.Request(\n'
         '    "http://127.0.0.1:9236/api/punch",\n'
         '    data=json.dumps({"user_id": "1001", "ts": "2026-12-29 08:32:00",\n'
         '                     "punch": 0, "device": "Main Gate"}).encode(),\n'
         '    headers={"X-API-Key": "YOUR_API_KEY",\n'
         '             "Content-Type": "application/json"}, method="POST")\n'
         'print(urllib.request.urlopen(req).read().decode())\n'))
A("<p><b>PHP</b>:</p>"
  + code('<?php\n'
         'file_get_contents("http://127.0.0.1:9236/api/punch", false, stream_context_create([\n'
         '  "http" => ["method"  => "POST",\n'
         '             "header" => "X-API-Key: YOUR_API_KEY\\r\\n"\n'
         '                       . "Content-Type: application/json\\r\\n",\n'
         '             "content" => json_encode(["user_id" => "1001",\n'
         '                            "ts" => "2026-12-29 08:32:00", "punch" => 0])]]));\n'))
A(ok("the response says <code>accepted: 1</code>, and the punch is already inside reports, "
     "dashboard counters and the outgoing relay."))
A(tip("From another PC on the LAN use the LAN URL shown in Connect (for example "
      "<code>http://192.168.1.20:9236/api/punch</code>) &mdash; remember to enable "
      "<b>LAN enabled</b> in Settings."))

A("<h3>8.2 Full API access (login token, all endpoints)</h3>"
  "<p>For reading/writing everything (people, shifts, reports) log in once and use the "
  "session token in the <code>X-Auth</code> header:</p>"
  + code('# 1. login -> token\ncurl -X POST http://127.0.0.1:9236/api/login \\\n'
         '  -H "Content-Type: application/json" \\\n'
         '  -d \'{"username":"admin","password":"YOUR_ADMIN_PASSWORD"}\'\n'
         '#    -> {"ok":true,"token":"a55a024e...","role":"admin",...}\n\n'
         '# 2. call any endpoint with it\ncurl "http://127.0.0.1:9236/api/report/daily?day=2026-12-29" \\\n'
         '  -H "X-Auth: a55a024e..."')
  + tbl(["Endpoint (GET)", "Returns"],
        [["<code>/api/dashboard</code>", "Counters, present-per-category, devices, feed"],
         ["<code>/api/persons?limit=50</code>", "People (paginated, with <code>total</code>)"],
         ["<code>/api/devices</code>", "Devices with online state"],
         ["<code>/api/logs?from=&amp;to=</code>", "Raw punches in a time range"],
         ["<code>/api/report/daily?day=</code>", "Per-person worked minutes, late, early, OT for a day"],
         ["<code>/api/report/range?from=&amp;to=</code>", "Totals over any period"],
         ["<code>/api/report/month?year=&amp;month=</code>", "Month matrix"],
         ["<code>/api/export/attendance?from=&amp;to=</code>", "CSV download"]]))

A("<h3>8.3 Outgoing &mdash; AdvAttend relays every punch to YOUR website</h3>")
A(step(1, "Create the receiver on your website",
       "<p>One URL that accepts a POST with this JSON and answers HTTP 200:</p>"
       + code('{ "user_id": "1001", "name": "Rahim Uddin",\n'
              '  "ts": "2026-01-15 08:32:00", "punch": 0, "device": "Main Gate" }')))
A(step(2, "Fill <b>Connect &rarr; Website relay</b>",
       "<p>Paste your receiver URL + a secret <b>Token</b>. AdvAttend sends it in both "
       "<code>X-AdvAttend-Token</code> and <code>Authorization: Bearer</code> headers &mdash; "
       "verify it server-side before trusting a punch. Optional: a users-list URL (GET, your site "
       "can push people to the hub) and a new-user URL (POST, the hub pushes device users to your "
       "site), with pull interval and batch size.</p>"))
A(step(3, "Enable relay &rarr; press <b>Test now</b>",
       "<p>A test punch travels the whole chain (device &rarr; hub &rarr; your site). Watch the "
       "<b>pending / failed / sent</b> counters and the <b>Outbox</b> table. If your site is down or "
       "the LAN drops, punches WAIT in the Outbox and retry automatically with backoff &mdash; "
       "nothing is ever lost. <b>Retry failed</b> re-queues errors; <b>Flush now</b> sends everything waiting.</p>"))
A(img("15-apikeys-webhooks", "Pull (your software fetches), Webhook out (we push to you, HMAC-signed), "
      "Webhooks to you, and the Sync log.", "api keys and webhooks"))
A(step(4, "Prefer webhooks instead of the relay? Also available",
       "<p><b>Connect &rarr; Webhooks to you &rarr; Add</b>: give your URL, pick events "
       "(punch, person saved, device online&hellip;). Every POST carries an HMAC signature header "
       "<code>X-AdvAttend-Signature: sha256=...</code> computed from your webhook secret &mdash; "
       "verify it to prove the call really came from AdvAttend.</p>"))
A(tbl(["Direction", "Use", "Auth"],
      [["Your software &rarr; AdvAttend", "<code>POST /api/punch</code> (single or batch)", "<code>X-API-Key</code> header"],
       ["Your software &rarr; AdvAttend (full API)", "Any endpoint", "<code>X-Auth</code> token from <code>/api/login</code>"],
       ["AdvAttend &rarr; your website", "Website relay (every punch, with outbox retries)", "<code>X-AdvAttend-Token</code> + <code>Authorization: Bearer</code>"],
       ["AdvAttend &rarr; your website (events)", "Webhooks (HMAC-signed)", "<code>X-AdvAttend-Signature: sha256=...</code>"]]))

# ================= PART 9 (v2.2.5) - connect from phone =================
A("<h2 id='p9'><span class='pt'>PART 9</span> &mdash; Connect from your phone &mdash; QR + token pass (new in v2.2.5)</h2>")
A("<p class='lead'>The hub is a small server on your PC. Every phone, tablet or PC on the "
  "<b>same Wi-Fi / office network</b> can open the console &mdash; and v2.2.5 makes that a "
  "one-tap job: the Dashboard shows a <b>QR code</b> and can <b>pass a token</b> to your phone, "
  "like AdvPrint Pro. No password typing, no app install, nothing to configure.</p>")
A(step(1, "Put the phone on the same Wi-Fi",
       "<p>Connect the phone to the <b>same Wi-Fi network</b> as the attendance PC "
       "(office Wi-Fi, not mobile data). This is the only preparation needed.</p>"))
A(step(2, "Open the console on the PC &rarr; Dashboard",
       "<p>The Dashboard now has the card <b>&ldquo;Connect from mobile &mdash; QR + token pass&rdquo;</b>. "
       "It shows the hub&rsquo;s real network address (for example "
       "<code>http://192.168.1.50:9236/ui</code>) and a QR code. If the PC has several network "
       "cards, pick the right address in the drop-down.</p>"))
A(img("02-dashboard", "The v2.2.5 dashboard &mdash; the &ldquo;Connect from mobile&rdquo; card shows the "
      "hub address and the QR code.", "dashboard with QR"))
A(step(3, "The easy way &mdash; pass a token to the phone",
       "<p>Tap <b>&ldquo;Pass token to my phone&rdquo;</b>. The card now shows a <b>pairing pass</b>: "
       "a 6-character code (for example <code>YBK9KM</code>), a 10-minute countdown, and the QR "
       "changes to a <b>pass QR</b>.</p>"
       "<p>Scan it with the phone camera (or open the pair link on the phone). The phone opens a "
       "small page that shows the hub name and the code &mdash; one tap on "
       "<b>&ldquo;Connect to this hub&rdquo;</b> and the console opens <b>already logged in as admin</b>. "
       "No password typing.</p>"))
A(img("20-pair-mobile", "What the phone shows after scanning &mdash; one tap connects.", "pair page on the phone"))
A(step(4, "You are in &mdash; the whole console on the phone",
       "<p>The phone now sees the same console as the PC: dashboard, devices, people, approvals, "
       "reports, settings. Every table scrolls sideways inside its card, so everything is usable "
       "on a small screen. Bookmark the address for next time; for a new pass just tap the "
       "button again.</p>"))
A(img("19-mobile-dash", "The paired phone &mdash; the full console, QR card included.", "paired phone"))
A(step(5, "Stay in control of who is connected",
       "<ul><li>The pass is <b>single-use</b> and <b>expires in 10 minutes</b> (1&ndash;60 min configurable on the API).</li>"
       "<li>Send the link by WhatsApp / e-mail if you prefer &mdash; opening it only <i>shows</i> the page; "
       "the code is burned only when someone taps <b>Connect to this hub</b>.</li>"
       "<li><b>Stop this pass</b> removes the code immediately; expired codes are wiped automatically.</li>"
       "<li>Every pass create / redeem / stop is written to the audit log (Settings area).</li>"
       "<li>Normal password login still works everywhere: type <code>http://&lt;pc-ip&gt;:9236/ui</code> "
       "on any phone or PC and log in with your accounts.</li></ul>"))
A(step(6, "From another PC &mdash; same network, no restriction",
       "<p>On any office PC open the browser and type the hub address "
       "<code>http://&lt;pc-ip&gt;:9236/ui</code> (the Dashboard card shows it; find the PC IP with "
       "<code>ipconfig</code> on Windows). No installation, no restriction &mdash; all features work "
       "exactly like on the host PC.</p>"))
A(step(7, "Optional &mdash; allow only specific IPs",
       "<p>By default <b>every device on the network may open the console</b>. Want to restrict it? "
       "<b>Settings &rarr; Access from the network</b> &rarr; type the allowed IPs, comma separated "
       "(for example <code>192.168.1.20, 192.168.1.21</code>) &rarr; Save settings. Empty = no restriction. "
       "The attendance PC itself (127.0.0.1) is always allowed, and the device push "
       "(<code>/iclock</code>) is never affected &mdash; biometric devices keep reporting.</p>"))
A(warn("A phone that cannot open the page needs the firewall allow once: Settings &rarr; "
       "Access from the network &rarr; <b>Copy firewall command</b> &rarr; run it once in PowerShell "
       "&lsquo;as Administrator&rsquo; on the attendance PC. Routers with &lsquo;AP / client isolation&rsquo; "
       "must have that option turned off."))
A(tbl(["Symptom on the phone", "Fix"],
      [["Page does not open / times out", "Phone not on the same Wi-Fi; firewall command not run yet; router AP isolation on"],
       ["&ldquo;code expired&rdquo; on the pair page", "Passes live 10 minutes &mdash; tap &lsquo;Pass token to my phone&rsquo; again for a new QR"],
       ["&ldquo;your IP is not allowed&rdquo;", "An IP allow-list is set &mdash; Settings &rarr; Access from the network &rarr; add the phone&rsquo;s IP or clear the field"],
       ["QR does not scan", "Tap the pair link instead (Copy pair link &rarr; send it to the phone)"]]))

# ================= PART 10 =================
A("<h2 id='p10'><span class='pt'>PART 10</span> &mdash; Daily use</h2>")
A("<h3>Shifts &amp; holidays</h3>"
  "<p><b>Shift &amp; Holiday</b> defines your shift library (start &ndash; end, grace minutes, "
  "half-day limit, OT rules) and the holidays of the year. Assign a shift per person or per group "
  "in the same tab.</p>")
A(img("10-shifts", "Shift &amp; Holiday &mdash; the shift library, assignment and holidays.", "shifts"))
A("<h3>Shift planner (the big one)</h3>"
  "<p><b>Shift planner</b> plans WHO works WHERE on EVERY day: shift library, groups, assignment "
  "rules (Everyone / Category / Department / Group / Person &mdash; person wins), rotate daily or "
  "weekly, weekday ticks, date range, copy previous week / 4 weeks / any range, click any person-day "
  "cell to override, undo, CSV import/export and clash detection (overlapping shifts turn red). "
  "Everything is saved on the server, so every admin sees the same plan &mdash; and the attendance "
  "engine uses it for computing late/early/OT.</p>")
A(img("11-planner", "Shift planner &mdash; rules, weekly grid, copy and CSV.", "planner"))
A("<h3>Approvals &amp; workforce modules</h3>"
  "<p><b>Approvals</b> processes punch corrections (a missed punch, a wrong time) with one click. "
  "The Workforce menu adds: shift roster, overtime, leave management, punch correction, late &amp; "
  "early rules, comp-off, remote check-in, visitor passes, device approval.</p>")
A(img("12-approvals", "Approvals &mdash; proposed corrections waiting for a decision.", "approvals"))
A("<h3>Reports</h3>"
  "<p><b>Report</b> holds Summary Reports (any date range, totals + per-person), Late-in / Early-out, "
  "Absent, Overtime &mdash; every table has CSV export; Transaction Report shows every raw punch.</p>")
A(img("13-reports", "Summary reports &mdash; filters, totals, export.", "reports"))
A("<h3>Live &amp; Workbench</h3>"
  "<p><b>Live</b> streams the raw hub&harr;device&harr;website traffic; <b>Workbench</b> is your "
  "one-screen daily desk; the <b>Feature catalogue</b> lists every capability with a link.</p>")
A(img("03-workbench", "Workbench &mdash; the daily desk.", "workbench"))
A(img("17-live", "Live &mdash; the raw hub &harr; website &harr; device stream, refreshing every 5 seconds.",
      "live"))
A(img("18-catalog", "Feature catalogue &mdash; every capability of AdvAttend on one screen, each with a "
      "&lsquo;Open&rsquo; link. Use it as a checklist to explore everything.", "feature catalogue"))

# ================= PART 11 =================
A("<h2 id='p11'><span class='pt'>PART 11</span> &mdash; Backup, reset password &amp; troubleshooting</h2>")
A("<h3>Backup &amp; restore</h3>")
A(step(1, "Where your data lives",
       "<p>Everything is one folder: <code>%USERPROFILE%\\.advattend</code> "
       "(Windows) or <code>~/.advattend</code> (Linux/macOS). Inside: "
       "<code>attendance.db</code> (all people, punches, reports, planner), "
       "<code>config.json</code> (settings, tokens), logs, and the automatic "
       "<code>upgrade-backup</code> copies.</p>"))
A(step(2, "Make a backup",
       "<p>Close nothing &mdash; just copy the folder somewhere safe, or use "
       "<b>Settings &rarr; Data &amp; backup &rarr; Download backup (CSV set)</b> for spreadsheet copies.</p>"))
A(step(3, "Restore",
       "<p>Install AdvAttend anywhere, stop the hub, put the copied <code>.advattend</code> folder "
       "back into the user's home folder, start the hub. All data returns.</p>"))
A("<h3>Forgot the admin password? One line</h3>"
  "<p>Open a command window in the package folder and run:</p>"
  + code("python tool\\windows\\hub\\advattend.py reset-admin      (Windows)\n"
         "python3 tool/unix/hub/advattend.py reset-admin          (Linux/macOS)")
  + "<p>&rarr; <code>admin / admin123</code> works again. Log in and change it immediately.</p>")
A("<h3>Everything else &mdash; troubleshooting table</h3>")
A(tbl(["Symptom", "Cause &amp; fix"],
      [["Console does not open at 127.0.0.1:9236",
        "The hub is not running. Start it: <code>run_hub.bat</code> (Windows) or "
        "<code>python3 tool/unix/hub/advattend.py serve</code>; read the log in "
        "<code>.advattend\\hub.log</code>"],
       ["<i>Port 9236 already in use</i>",
        "An old AdvAttend instance is running &mdash; use the tray icon Exit, or restart the PC"],
       ["Device added but stays offline",
        "1) <code>ping DEVICE_IP</code> must reply &nbsp;2) IP/port 4370 must match the device "
        "&nbsp;3) Windows firewall &rarr; Allow AdvAttend &nbsp;4) In pull mode the device IP must be "
        "on the same network as the PC"],
       ["PUSH device never appears",
        "On the device: ADMS server IP must be the PC's IPv4 (not 127.0.0.1), port 9236; the PC "
        "firewall must allow inbound 9236; then approve it under Workforce &rarr; Device approval"],
       ["Punches from devices show but reports look wrong",
        "Check shifts &amp; the Shift planner rules &mdash; the engine follows: date override &rarr; "
        "planner rule &rarr; assigned shift; check Settings &rarr; Attendance rules thresholds"],
       ["API says 401 &ldquo;auth required&rdquo;",
        "Add the <code>X-API-Key</code> header (create the key in Connect &rarr; API keys), or "
        "use the <code>X-Auth</code> token from <code>/api/login</code>"],
       ["API says 403 &ldquo;lacks write scope&rdquo;",
        "The key was created read-only &mdash; create a new key with scopes read,write"],
       ["Relay shows failed / pending",
        "Your website did not answer 200. Test the receiver URL with curl; fix it, then press "
        "<b>Retry failed</b> / <b>Flush now</b> in the Outbox &mdash; punches were not lost"],
       ["Install shows <i>&ldquo;Error opening file for writing&hellip; runtime_bz2.pyd&rdquo;</i> "
        "(old versions)",
        "The old AdvAttend is still running. v" + VERSION + " setups close it automatically; if "
        "you still see this window, click <b>Abort</b>, close AdvAttend (tray icon near the "
        "clock &rarr; right-click &rarr; <b>Exit</b>) &mdash; or restart the PC &mdash; then run "
        "Setup again. See PART 3"],
       ["Two clicks on Setup interrupted? It cannot anymore",
        "v" + VERSION + " stops the old version, backs up data and retries automatically &mdash; "
        "see PART 3"],
       ["I deleted the old version before installing",
        "No data loss: install the new one &mdash; it finds the kept data in "
        "<code>%USERPROFILE%\\.advattend</code> automatically"]]))
A("<h3>Know the folders (mental map)</h3>")
A(tbl(["Path", "What it is"],
      [["<code>%LocalAppData%\\Programs\\AdvAttend</code>", "The program (Windows Setup install)"],
       ["Your unzipped package folder", "The program (portable / Linux / macOS)"],
       ["<code>%USERPROFILE%\\.advattend</code> / <code>~/.advattend</code>",
        "YOUR DATA &mdash; database, settings, logs, upgrade backups. Never deleted by Setup or uninstall"]]))

A("</div>")
A("<footer>AdvAttend v" + VERSION + " &middot; The Complete A&ndash;Z Setup Guide &middot; "
  "&copy; Bit Dream IT &mdash; Innovative IT Solution &middot; MIT license<br>"
  "<span style='color:#6b7fb3'>Console: http://127.0.0.1:9236/ui &middot; Punch API: POST "
  "http://127.0.0.1:9236/api/punch &middot; Data: %USERPROFILE%\\.advattend</span></footer>")
A("</body></html>")

html = "\n".join(H)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print("[OK] wrote %s  (%.1f KB)" % (os.path.relpath(OUT, ROOT), len(html) / 1024))


