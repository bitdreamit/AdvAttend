#!/usr/bin/env python3
"""Console UI upgrade part 3: rewritten guide (new views + v2.2 branding).
Run from repo root."""
C = "tool/windows/hub/console.html"
lines = open(C, encoding="utf-8", newline="").read().split("\n")

start = next(i for i, l in enumerate(lines) if l.startswith("function buildGuide(){"))
end = next(i for i, l in enumerate(lines)
           if i > start and l.startswith("function scrollToGuide"))
new = r'''function buildGuide(){
  $("#guideBody").innerHTML = [
    '<div class="gsec" id="g-start"><h3>1. Start the hub</h3>' +
    '<p>Double-click <span class="kbd">run_hub.bat</span> (Windows) or run <span class="kbd">python tool/windows/hub/advattend.py serve</span>. The hub starts on port <b>9236</b> and this console opens at <span class="kbd">http://127.0.0.1:9236/ui</span>.</p>' +
    shotHtml("start", "Windows: double-click run_hub.bat - the hub window shows the console URL") +
    '</div>',

    '<div class="gsec" id="g-login"><h3>2. Sign in</h3>' +
    '<p>First-run accounts: <b>admin / admin123</b>, <b>operator / operator123</b>, <b>viewer / viewer123</b>. Admin manages everything; operator manages people, devices and punches; viewer is read-only. Change these passwords in Settings right after the first login.</p>' +
    shotHtml("login", "The login screen - sign in with admin / admin123") +
    '</div>',

    '<div class="gsec" id="g-dash"><h3>3. Dashboard</h3>' +
    '<p>Live overview: present / absent / half-day counters per day, present-by-category bars, the 7-day punch trend, device status, a to-do panel (approvals + commands + outbox) and a live punch feed. Use the date picker to browse any past day.</p>' +
    shotHtml("dashboard", "Dashboard - today at a glance, with live punch feed") +
    '</div>',

    '<div class="gsec" id="g-devices"><h3>4. Add your ZKTeco devices</h3>' +
    '<ul><li><b>Pull mode</b> (most common): click <b>Add device</b>, enter the device IP, port <b>4370</b> and its comm key. The hub polls it every few seconds, reads punches and syncs time.</li>' +
    '<li><b>Push mode</b>: devices configured to push to the hub appear in the connection queue - approve them in <b>Device approval</b>.</li>' +
    '<li><b>Simulator</b>: generates demo punches so you can explore the whole system without hardware.</li></ul>' +
    '<p>New devices can be added <b>disabled</b> and approved later in the Device approval view - nothing feeds punches before an admin approves them.</p>' +
    shotHtml("devices", "Device Control - add, test, enable and command ZKTeco devices") +
    '</div>',

    '<div class="gsec" id="g-users"><h3>5. Personnel</h3>' +
    '<p>Employees live in <b>Employee</b> (name, user ID, category, department, designation, phone, email, card number) and the org tree in <b>Organization</b>. Import a whole CSV from the Employee tab, or export what you have any time. Categories (Student, Teacher, Staff, Visitor...) colour-code the dashboard bars.</p>' +
    shotHtml("users", "Employee list - full CRUD, CSV import / export, categories") +
    '</div>',

    '<div class="gsec" id="g-shifts"><h3>6. Shifts &amp; rules</h3>' +
    '<p>Create shifts (start / end / grace / early-out / half-day / work hours / cross-midnight / colour) in <b>Shift &amp; Holiday</b>, assign them per employee in the <b>Shift roster</b>, add holidays, and tune the global <b>Late &amp; early rules</b> (grace, late flag, OT threshold, auto-absent, weekend days). Shift-level assignment always wins over the global rule.</p>' +
    shotHtml("shifts", "Shift & Holiday - shifts, holidays and the roster behind them") +
    '</div>',

    '<div class="gsec" id="g-reports"><h3>7. Attendance &amp; reports</h3>' +
    '<p><b>Transaction Report</b> is the raw punch log (filter by person / device / day). The Report group gives you <b>Summary Reports</b> (per-day matrix), <b>Late-in / Early-out</b>, <b>Absent</b>, <b>Overtime</b> (monthly OT hours per employee) and <b>Manual Punch</b>. Everything exports to CSV.</p>' +
    shotHtml("attendance", "Transaction Report - every punch, filterable, exportable") +
    '</div>',

    '<div class="gsec" id="g-modules"><h3>8. Workforce modules</h3>' +
    '<ul><li><b>Shift roster</b> - assign each employee a shift; the calculation engine applies it from the next punch.</li>' +
    '<li><b>Overtime</b> - monthly OT hours per employee, computed from punches beyond the shift length (above the OT threshold).</li>' +
    '<li><b>Leave management</b> - apply (Annual / Sick / Casual / Comp-off / Unpaid / Maternity), admin approves, balances stay in the ledger.</li>' +
    '<li><b>Comp-off</b> - compensatory off for holiday / weekend duty, same approval flow.</li>' +
    '<li><b>Punch correction</b> - operator proposes a missed punch with a reason; admin approves and the punch is inserted into attendance.</li>' +
    '<li><b>Remote check-in</b> - punch an off-site employee from the console (same trusted pipeline, source: manual).</li>' +
    '<li><b>Visitor passes</b> - register guests, issue a pass number, check out on exit.</li>' +
    '<li><b>Device approval</b> - devices added disabled wait here until an admin approves them.</li></ul>' +
    shotHtml("leaves", "Leave management - apply, approve, track") +
    shotHtml("visitors", "Visitor passes - register, check in / out") +
    '</div>',

    '<div class="gsec" id="g-sync"><h3>9. Connect any software</h3>' +
    '<p>The middleware side: give your website / HR software the punch receiver URL, a secret token, and let <b>website relay</b> push every punch - with an offline outbox that retries with backoff. Pull your user list from the website on an interval, or let the hub POST new device users to you. API keys and webhooks for machine-to-machine access live here too.</p>' +
    shotHtml("sync", "Connect Any Software - relay, outbox, user sync, API keys") +
    '</div>',

    '<div class="gsec" id="g-settings"><h3>10. Settings &amp; safety</h3>' +
    '<p>Change passwords, pick the theme, set the LAN binding, manage auth users, and use <b>Diagnostics</b> (About tab) for the self-check. The SQLite database lives in your data folder - shown at the bottom bar - back it up any time. Auto-start at login is one toggle away.</p>' +
    shotHtml("settings", "Settings - passwords, theme, LAN, users, backups") +
    '</div>',

    '<div class="gsec" id="g-build"><h3>11. Build from source</h3>' +
    '<p>The whole product builds from this folder: run <span class="kbd">build.cmd</span> on Windows (install NSIS once: <span class="kbd">winget install NSIS.NSIS</span>) and you get the Setup EXE, the Linux .deb and SHA256 checksums in <span class="kbd">dist\\</span>. See <span class="kbd">docs/BUILD-WINDOWS.md</span>.</p>' +
    '</div>'
  ].join("");
  var sp = document.createElement("div");
  sp.id = "g-logs";
  $("#guideBody").appendChild(sp);
}'''.replace("function scrollToGuide", "function scrollToGuide")  # keep end intact

lines[start:end] = new.split("\n")
open(C, "w", encoding="utf-8", newline="").write("\n".join(lines))
print("[OK] buildGuide rewritten (lines %d-%d)" % (start + 1, end))
