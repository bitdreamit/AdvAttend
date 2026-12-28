#!/usr/bin/env python3
"""Console rebuild pipeline: restore original console.html from the
shipped source zip, then re-apply every UI upgrade with exact literal
anchors (panels f1-f9 only, CSS, sidebar, JS loaders, guide, shots).
Run from repo root after the hub patches are in place."""
import base64
import json
import sys
import re
import subprocess
import zipfile

ZIP = "/home/z/my-project/download/AdvAttend-2.2.0-source.zip"
C = "tool/windows/hub/console.html"

# ================================================== 1. restore original
z = zipfile.ZipFile(ZIP)
s = z.read("AdvAttend-2.2.0-source/tool/windows/hub/console.html").decode("utf-8")
orig_len = len(s)
assert s.count("<script>") == s.count("</script>"), "zip copy inconsistent"
print("[1] restored original console.html (%d bytes)" % orig_len)

# ================================================== 2. CSS upgrade
old_btn = """.btn{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:8px;
background:var(--btn-bg);font-size:11.5px;font-weight:600;color:var(--ink-2);
box-shadow:var(--sh-1);border:1px solid var(--line);cursor:pointer;user-select:none;white-space:nowrap}
.btn:hover{filter:brightness(.97)}
.btn.blue{background:var(--grad-accent);color:var(--on-accent);border-color:var(--accent-border)}
.btn.danger{background:var(--err-bg);color:var(--err);border-color:var(--err-line)}
.btn.ok{background:var(--ok-bg);color:var(--ok);border-color:var(--ok-line)}
.btn:disabled{opacity:.5;cursor:not-allowed}
.inp,select.inp,textarea.inp{background:var(--input-bg);border:1px solid var(--line-2);border-radius:8px;
padding:6px 10px;font-size:12.5px;color:var(--ink);font-family:var(--ui);outline:none;min-width:0}
.inp:focus{box-shadow:var(--ring);border-color:var(--blue)}
textarea.inp{font-family:var(--mono);font-size:11.5px;resize:vertical}
label.f{display:flex;flex-direction:column;gap:4px;font-size:11px;font-weight:600;color:var(--ink-2)}"""
new_btn = """.btn{display:inline-flex;align-items:center;gap:7px;padding:7px 14px;border-radius:9px;
background:linear-gradient(180deg,#ffffff,#f3f6fb);font-size:12px;font-weight:600;color:var(--ink-2);
box-shadow:var(--sh-1);border:1px solid var(--line);cursor:pointer;user-select:none;white-space:nowrap;
transition:filter .12s,box-shadow .12s,transform .05s}
.btn:hover{filter:brightness(.985);box-shadow:var(--sh-2)}
.btn:active{transform:translateY(1px)}
.btn.blue{background:var(--grad-accent);color:var(--on-accent);border-color:var(--accent-border);
box-shadow:0 1px 2px rgba(29,78,216,.35)}
.btn.blue:hover{filter:brightness(1.06)}
.btn.danger{background:var(--err-bg);color:var(--err);border-color:var(--err-line)}
.btn.ok{background:var(--ok-bg);color:var(--ok);border-color:var(--ok-line)}
.btn.ghost{background:transparent;box-shadow:none;border-color:var(--line-2)}
.btn:disabled{opacity:.5;cursor:not-allowed}
.inp,select.inp,textarea.inp{background:var(--input-bg);border:1.5px solid var(--line-2);border-radius:9px;
padding:8px 12px;font-size:13px;color:var(--ink);font-family:var(--ui);outline:none;min-width:0;
transition:border-color .12s,box-shadow .12s}
.inp:hover{border-color:var(--line-3)}
.inp:focus{box-shadow:var(--ring);border-color:var(--blue)}
.inp::placeholder{color:var(--ph)}
select.inp{cursor:pointer}
textarea.inp{font-family:var(--mono);font-size:12px;resize:vertical;line-height:1.5}
label.f{display:flex;flex-direction:column;gap:5px;font-size:11.5px;font-weight:700;color:var(--ink-2);
letter-spacing:.01em}
/* ---- v2.2 forms & tables polish ---- */
.frow{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px 14px;align-items:end}
.fcard{background:var(--panel);border:1px solid var(--line);border-radius:var(--r-card);
padding:16px;box-shadow:var(--sh-1)}
.fnote{font-size:11.5px;color:var(--muted);font-weight:500}
.fbox{border-radius:var(--r-card);box-shadow:var(--sh-1);border:1px solid var(--line);
overflow:hidden;background:var(--panel)}
.fbox th{background:var(--surface-2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;
color:var(--ink-2);padding:10px 14px;border-bottom:1px solid var(--line);white-space:nowrap}
.fbox td{padding:11px 14px;font-size:12.5px;border-bottom:1px solid var(--line-soft);vertical-align:middle}
.fbox tbody tr:last-child td{border-bottom:0}
.fbox tbody tr:hover{background:var(--tbl-hover)}
.fbox td .btn{padding:4px 10px;font-size:11px}
.empty{padding:26px;text-align:center;color:var(--muted);font-size:12.5px}
.stat .lbl{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
@media (max-width:640px){.cards.c4{grid-template-columns:1fr 1fr}.cards.c2{grid-template-columns:1fr}
.frow{grid-template-columns:1fr}}"""
assert old_btn in s, "CSS anchor missing in original"
s = s.replace(old_btn, new_btn, 1)
print("[2] CSS upgraded")

# ================================================== 3. sidebar
s = s.replace("<summary>Modules (planned)</summary>", "<summary>Modules</summary>")
s = s.replace("<summary>Sample screens (planned)</summary>", "<summary>Workforce</summary>")
s = s.replace('<div class="sb-item" data-tab="modules"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="2" width="14" height="20" rx="3"/><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3"/></svg><span>Access Control</span></div>',
              '<div class="sb-item" data-tab="devicecmds"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="2" width="14" height="20" rx="3"/><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3"/></svg><span>Access Control</span></div>')
s = s.replace('<div class="sb-item" data-tab="modules"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="4"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7"/><path d="M17 3.5a4 4 0 0 1 0 9"/><path d="M22 21c0-3-1.5-5.4-4-6.4"/></svg><span>Visitor</span></div>',
              '<div class="sb-item" data-tab="f8"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="4"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7"/><path d="M17 3.5a4 4 0 0 1 0 9"/><path d="M22 21c0-3-1.5-5.4-4-6.4"/></svg><span>Visitor Passes</span></div>')
for name in ("Payroll", "Meeting", "MTD"):
    s, n = re.subn(r'<div class="sb-item" data-tab="modules">(?:(?!</div>).)*<span>'
                   + name + r'</span></div>', "", s, count=1, flags=re.S)
    assert n == 1, "sidebar item not removed: " + name
print("[3] sidebar de-placeholderd")

# ================================================== 4. panels f1-f9 (literal anchors)
sys.path.insert(0, "scripts")
from ui_panels import PANELS  # noqa: E402  (markup dict f1..f9)

def swap_panel(s, pid, end_pid, markup):
    a = s.find('<div class="panel" id="%s">' % pid)
    b = s.find('<div class="panel" id="%s">' % end_pid)
    assert 0 < a < b, "panel anchor pair missing: %s -> %s" % (pid, end_pid)
    return s[:a] + markup + s[b:]

ends = {"f1": "f2", "f2": "f3", "f3": "f4", "f4": "f5", "f5": "f6",
        "f6": "f7", "f7": "f8", "f8": "f9", "f9": "f10"}
for pid, end_pid in ends.items():
    s = swap_panel(s, "panel-" + pid, "panel-" + end_pid, PANELS[pid])
print("[4] panels f1-f9 replaced (literal anchors, f9 ends at f10)")

# ================================================== 5. module map panel
a = s.find('<div class="panel" id="panel-modules">')
b = s.find('<div class="panel" id="panel-guide">', a)
assert 0 < a < b
s = s[:a] + '''<div class="panel" id="panel-modules">
  <div class="p-head"><div><h2>Module map</h2><div class="desc">The ZKBioTime module map, AdvAttend edition - what ships in this build and what is on the roadmap.</div></div></div>
  <div class="grid2">
    <div class="card"><div class="ch"><span>Access Control</span><span class="chip ok">live</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Device commands (set time, restart, sync users) + device approval - see Access Control / Device Control in the sidebar.</p></div></div>
    <div class="card"><div class="ch"><span>Visitor</span><span class="chip ok">live</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Registration, check-in / check-out, pass numbers - the Visitor Passes view.</p></div></div>
    <div class="card"><div class="ch"><span>Workforce</span><span class="chip ok">live</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Shift roster, overtime, leave management, comp-off, punch correction, late &amp; early rules, remote check-in, device approval.</p></div></div>
    <div class="card"><div class="ch"><span>Payroll</span><span class="chip">roadmap v2.3</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Formulas, payroll structure, loans, salary advance, reimbursement, calculation.</p></div></div>
    <div class="card"><div class="ch"><span>Meeting</span><span class="chip">roadmap v2.3</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Rooms, transactions, reports.</p></div></div>
    <div class="card"><div class="ch"><span>MTD (Mobile Time &amp; Duty)</span><span class="chip">roadmap v2.3</span></div><div class="cb"><p style="font-size:12px;color:var(--ink-2)">Dashboard, real-time monitoring, transactions - the mobile app side of the middleware.</p></div></div>
  </div>
</div>
''' + s[b:]
print("[5] module map panel rewritten")

# ================================================== 6. JS loaders
JS = open("scripts/ui_js_block.js", encoding="utf-8").read()
anchor = "  var loaders = {"
assert anchor in s
s = s.replace(anchor, JS + "\n" + anchor, 1)
old_map = "manual: loadManual, modules: function(){} };"
assert old_map in s
s = s.replace(old_map,
              "manual: loadManual, modules: function(){}, "
              "f1: loadRoster, f2: loadOTSummary, f3: loadLeaves, f4: loadCorr, "
              "f5: loadRules, f6: loadCompoff, f7: loadRemote, f8: loadVisitors, "
              "f9: loadDevAppr };", 1)
print("[6] JS loaders wired")

# ================================================== 7. guide rewrite
lines = s.split("\n")
start = next(i for i, l in enumerate(lines) if l.startswith("function buildGuide(){"))
end = next(i for i, l in enumerate(lines)
           if i > start and l.startswith("function scrollToGuide"))
new_guide = open("scripts/ui_guide_block.js", encoding="utf-8").read().rstrip("\n")
lines[start:end] = new_guide.split("\n")
s = "\n".join(lines)
print("[7] buildGuide rewritten")

# ================================================== 8. OT loader rewire
old_ot = '''function _otLoad(){
  var v = ($("#otMonth").value || "").split("-");
  if (v.length !== 2) return;
  var total = 0;
  api("/api/report/range?from=" + v[0] + "-" + v[1] + "-01&to=" +
      v[0] + "-" + v[1] + "-31", function(j){
    var acc = {};
    (j.rows || []).forEach(function(r){
      var wh = parseFloat(r.work_hours || 8) * 60;
      var ot = (r.worked_min || 0) - wh;
      if (ot <= 0) return;
      if (ot < (parseFloat(_wsetting("ot_min", "0")) || 0)) return;
      var a = acc[r.user_id] = acc[r.user_id] ||
        {name: r.name, days: 0, ot: 0, last: ""};
      a.days += 1;
      a.ot += ot;
      if (r.day > a.last) a.last = r.day;
      total += ot;
    });
    var keys = Object.keys(acc);
    $("#otTotal").textContent = Math.round(total / 60) + " OT hours this month";
    $("#otRows").innerHTML = keys.length ? keys.map(function(uid){
      var a = acc[uid];
      return "<tr><td><b>" + esc(a.name) + "</b></td><td class=\\"mono\\">" + esc(uid) +
        "</td><td>" + a.days + "</td><td><b>" + (a.ot / 60).toFixed(1) +
        " h</b></td><td class=\\"mono\\">" + esc(a.last) + "</td></tr>";
    }).join("") : _emptyRow(5, "no overtime recorded in " + $("#otMonth").value);
  });
}'''
new_ot = '''function _otLoad(){
  var v = ($("#otMonth").value || "").split("-");
  if (v.length !== 2) return;
  api("/api/report/ot?year=" + parseInt(v[0], 10) + "&month=" +
      parseInt(v[1], 10), function(j){
    var rows = j.rows || [];
    var total = rows.reduce(function(a, r){ return a + r.ot; }, 0);
    $("#otTotal").textContent = (total / 60).toFixed(1) + " OT hours this month";
    $("#otRows").innerHTML = rows.length ? rows.map(function(r){
      return "<tr><td><b>" + esc(r.name) + "</b></td><td class=\\"mono\\">" + esc(r.user_id) +
        "</td><td>" + r.days + "</td><td><b>" + (r.ot / 60).toFixed(1) +
        " h</b></td><td class=\\"mono\\">" + esc(r.last) + "</td></tr>";
    }).join("") : _emptyRow(5, "no overtime recorded in " + $("#otMonth").value);
  });
}'''
assert old_ot in s, "old OT loader not found"
s = s.replace(old_ot, new_ot, 1)
print("[8] OT loader rewired to /api/report/ot")

# ================================================== 9. fresh screenshots
order = ["start", "login", "dashboard", "devices", "users", "attendance",
         "shifts", "leaves", "visitors", "rules", "sync", "settings"]
shots = {}
for k in order:
    shots[k] = base64.b64encode(open("/tmp/shots/%s.jpg" % k, "rb").read()).decode()
marker = 'window.GUIDE_SHOTS = /*SHOTS*/'
a = s.find(marker)
b = s.find("/*SHOTS*/;", a)
assert 0 < a < b, "shots block anchors missing"
s = s[:a + len(marker)] + json.dumps(shots)[:-1] + s[b:]
print("[9] GUIDE_SHOTS swapped (%d shots)" % len(shots))

open(C, "w", encoding="utf-8", newline="").write(s)

# ================================================== 10. verify
blocks = re.findall(r"<script>(.*?)</script>", s, re.S)
ok = True
for i, js in enumerate(blocks):
    if len(js) < 40:
        continue
    open("/tmp/pv%d.js" % i, "w").write(js)
    r = subprocess.run(["node", "--check", "/tmp/pv%d.js" % i],
                       capture_output=True, text=True)
    if r.returncode:
        ok = False
        print("block %d ERROR:" % i, r.stderr[:400])
print("[10] script blocks parse:", ok, "| total: %d bytes" % len(s))
assert ok
