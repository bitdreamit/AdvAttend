#!/usr/bin/env python3
"""Console UI upgrade part 1: CSS polish, sidebar de-placeholder,
real panels f1-f9 (ZKBioTime parity). Run from repo root."""
import re

C = "tool/windows/hub/console.html"
s = open(C, encoding="utf-8", newline="").read()
orig_len = len(s)

# ================================================================ 1 CSS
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
assert old_btn in s, "btn/inp CSS block not found"
s = s.replace(old_btn, new_btn, 1)

# ============================================================= 2 sidebar
s = s.replace("<summary>Modules (planned)</summary>", "<summary>Modules</summary>")
s = s.replace("<summary>Sample screens (planned)</summary>", "<summary>Workforce</summary>")
# Access Control -> the real Device Command view
s = s.replace('<div class="sb-item" data-tab="modules"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="2" width="14" height="20" rx="3"/><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3"/></svg><span>Access Control</span></div>',
              '<div class="sb-item" data-tab="devicecmds"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="2" width="14" height="20" rx="3"/><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3"/></svg><span>Access Control</span></div>')
# Visitor -> real visitor passes view (f8)
s = s.replace('<div class="sb-item" data-tab="modules"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="4"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7"/><path d="M17 3.5a4 4 0 0 1 0 9"/><path d="M22 21c0-3-1.5-5.4-4-6.4"/></svg><span>Visitor</span></div>',
              '<div class="sb-item" data-tab="f8"><svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="8" r="4"/><path d="M2 21c0-3.9 3.1-7 7-7s7 3.1 7 7"/><path d="M17 3.5a4 4 0 0 1 0 9"/><path d="M22 21c0-3-1.5-5.4-4-6.4"/></svg><span>Visitor Passes</span></div>')
# drop roadmap-only items (Payroll / Meeting / MTD live in the Feature catalogue)
for name in ("Payroll", "Meeting", "MTD"):
    s, n = re.subn(r'<div class="sb-item" data-tab="modules">(?:(?!</div>).)*<span>' +
                   name + r'</span></div>', "", s, count=1, flags=re.S)
    assert n == 1, "sidebar item not removed: " + name

# ============================================================= 3 panels
def replace_panel(s, pid, end_pid, markup):
    a = s.rfind('<div class="panel"', 0, s.find('id="%s"' % pid))
    b = s.rfind('<div class="panel"', 0, s.find('id="%s"' % end_pid))
    assert 0 <= a < b, "panel range not found: %s" % pid
    return s[:a] + markup + s[b:]

P = []
P.append('''<div class="panel" id="panel-f1">
  <div class="p-head"><div><h2>Shift roster</h2><div class="desc">Assign each employee to a shift - the assignment drives late/early/half-day calculation for every future punch.</div></div><span class="chip" id="rosterCount">-</span></div>
  <div class="card" style="margin-top:12px">
    <div class="ch"><span>People &amp; shifts</span><input class="inp" id="rosterQ" placeholder="Search person..." style="max-width:220px"></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Employee</th><th>User ID</th><th>Current shift</th><th>Assign shift</th></tr></thead><tbody id="rosterRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f2">
  <div class="p-head"><div><h2>Overtime</h2><div class="desc">Extra hours beyond each shift's work_hours, aggregated per employee from the raw punches.</div></div><span class="chip" id="otTotal">-</span></div>
  <div class="card" style="margin-top:12px">
    <div class="ch"><span>Monthly OT summary</span>
      <span style="display:flex;gap:8px;align-items:center"><input class="inp" type="month" id="otMonth" style="width:170px"><button class="btn blue" id="otLoad">Load</button></span></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Employee</th><th>User ID</th><th>Days worked</th><th>OT hours</th><th>Last OT day</th></tr></thead><tbody id="otRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f3">
  <div class="p-head"><div><h2>Leave management</h2><div class="desc">Apply, approve and track leave. Approved leave days count as excused absence in the reports.</div></div><span class="chip" id="leaveCount">-</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Employee<select class="inp" id="leavesPerson"></select></label>
      <label class="f">Type<select class="inp" id="leavesType"><option>Annual</option><option>Sick</option><option>Casual</option><option>Comp-off</option><option>Unpaid</option><option>Maternity</option></select></label>
      <label class="f">From<input class="inp" type="date" id="leavesFrom"></label>
      <label class="f">To<input class="inp" type="date" id="leavesTo"></label>
      <label class="f">Days<input class="inp" type="number" id="leavesDays" value="1" min="0.5" step="0.5"></label>
    </div>
    <div class="frow" style="margin-top:10px">
      <label class="f" style="grid-column:span 2">Reason<input class="inp" id="leavesReason" placeholder="reason (optional)" maxlength="200"></label>
      <button class="btn blue" id="leavesApply" style="height:36px">Apply leave</button>
      <label class="f">Show<select class="inp" id="leavesFilter"><option value="all">All</option><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select></label>
    </div>
  </div>
  <div class="card" style="margin-top:12px"><div class="ch"><span>Leave requests</span></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Employee</th><th>Type</th><th>Range</th><th>Days</th><th>Status</th><th>Actions</th></tr></thead><tbody id="leavesRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f4">
  <div class="p-head"><div><h2>Punch correction</h2><div class="desc">Propose a missed or wrong punch; an admin approves it and the punch is inserted into the attendance record.</div></div><span class="chip" id="corrCount">-</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Employee<select class="inp" id="corrPerson"></select></label>
      <label class="f">Date &amp; time<input class="inp" type="datetime-local" id="corrTs"></label>
      <label class="f">Punch<select class="inp" id="corrPunch"><option value="0">IN</option><option value="1">OUT</option></select></label>
      <label class="f" style="grid-column:span 2">Reason<input class="inp" id="corrReason" placeholder="why is this punch missing / wrong" maxlength="200"></label>
      <button class="btn blue" id="corrPropose" style="height:36px">Propose</button>
    </div>
  </div>
  <div class="card" style="margin-top:12px"><div class="ch"><span>Corrections</span></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Employee</th><th>Proposed time</th><th>Punch</th><th>Reason</th><th>State</th><th>Actions</th></tr></thead><tbody id="corrRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f5">
  <div class="p-head"><div><h2>Late &amp; early rules</h2><div class="desc">The global attendance rules engine - these values drive late-in, early-out, overtime, half-day and auto-absent for every shift without its own override.</div></div><span class="chip">live settings</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Late grace (min)<input class="inp" type="number" id="ruleGrace" min="0"><span class="fnote">Punches within grace are on-time.</span></label>
      <label class="f">Late flag after (min)<input class="inp" type="number" id="ruleLate" min="0"><span class="fnote">Beyond this the day is marked LATE.</span></label>
      <label class="f">Early-out grace (min)<input class="inp" type="number" id="ruleEarlyOut" min="0"><span class="fnote">Early leave within grace is fine.</span></label>
      <label class="f">Early-out flag after (min)<input class="inp" type="number" id="ruleEarly" min="0"></label>
    </div>
    <div class="frow" style="margin-top:10px">
      <label class="f">OT counts after (min)<input class="inp" type="number" id="ruleOT" min="0"><span class="fnote">Extra minutes beyond shift length that become overtime.</span></label>
      <label class="f">Half-day after (min)<input class="inp" type="number" id="ruleHalf" min="0"><span class="fnote">Worked less than this = HALF DAY.</span></label>
      <label class="f">Auto-absent<input type="checkbox" id="ruleAbsent" style="width:18px;height:18px"><span class="fnote">Mark missing employees absent automatically at day end.</span></label>
    </div>
    <div class="frow" style="margin-top:10px">
      <div class="f"><span style="font-size:11.5px;font-weight:700;color:var(--ink-2)">Weekend days</span>
        <div id="ruleWeekend" style="display:flex;gap:10px;flex-wrap:wrap;font-size:12px"></div>
      </div>
    </div>
    <div style="margin-top:14px"><button class="btn blue" id="ruleSave">Save rules</button> <span class="fnote">Applies to every future calculation immediately.</span></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f6">
  <div class="p-head"><div><h2>Comp-off</h2><div class="desc">Compensatory time off for working on a holiday or weekend - approve it from Leave management once earned.</div></div><span class="chip" id="cofCount">-</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Employee<select class="inp" id="cofPerson"></select></label>
      <label class="f">Worked on (date)<input class="inp" type="date" id="cofDate"></label>
      <label class="f">Days<input class="inp" type="number" id="cofDays" value="1" min="0.5" step="0.5"></label>
      <label class="f" style="grid-column:span 2">Reason<input class="inp" id="cofReason" placeholder="e.g. holiday deployment" maxlength="200"></label>
      <button class="btn blue" id="cofApply" style="height:36px">Request comp-off</button>
    </div>
  </div>
  <div class="card" style="margin-top:12px"><div class="ch"><span>Comp-off ledger</span></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Employee</th><th>Range</th><th>Days</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead><tbody id="cofRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f7">
  <div class="p-head"><div><h2>Remote check-in</h2><div class="desc">Let an employee punch from this console when they are off-site - it uses the same trusted punch pipeline as the devices (source: manual).</div></div><span class="chip">live</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Employee<select class="inp" id="remotePerson"></select></label>
      <label class="f" style="grid-column:span 2">Note<input class="inp" id="remoteNote" placeholder="e.g. client visit" maxlength="200"></label>
    </div>
    <div style="margin-top:14px;display:flex;gap:10px;align-items:center">
      <button class="btn ok" id="remoteIn" style="height:40px;padding:8px 22px">Check IN</button>
      <button class="btn danger" id="remoteOut" style="height:40px;padding:8px 22px">Check OUT</button>
      <span class="fnote">Recorded at the current server time.</span>
    </div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f8">
  <div class="p-head"><div><h2>Visitor passes</h2><div class="desc">Temporary entry for guests - register at reception, hand over a pass number, check out when they leave.</div></div><span class="chip" id="visInside">-</span></div>
  <div class="fcard" style="margin-top:12px">
    <div class="frow">
      <label class="f">Name<input class="inp" id="visName" placeholder="full name" maxlength="120"></label>
      <label class="f">Organization<input class="inp" id="visOrg" maxlength="120"></label>
      <label class="f">Phone<input class="inp" id="visPhone" maxlength="40"></label>
      <label class="f">ID / NID<input class="inp" id="visId" maxlength="60"></label>
    </div>
    <div class="frow" style="margin-top:10px">
      <label class="f">Host<input class="inp" id="visHost" placeholder="whom to meet" maxlength="120"></label>
      <label class="f">Purpose<input class="inp" id="visPurpose" maxlength="200"></label>
      <label class="f">Pass no.<input class="inp" id="visPass" placeholder="badge number" maxlength="40"></label>
      <button class="btn blue" id="visRegister" style="height:36px">Register &amp; check in</button>
    </div>
  </div>
  <div class="card" style="margin-top:12px"><div class="ch"><span>Visitors</span></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Name</th><th>Org</th><th>Host</th><th>Pass</th><th>Checked in</th><th>Checked out</th><th>Status</th><th>Actions</th></tr></thead><tbody id="visRows"></tbody></table></div></div>
  </div>
</div>''')
P.append('''<div class="panel" id="panel-f9">
  <div class="p-head"><div><h2>Device approval</h2><div class="desc">Devices added as disabled stay here until an admin approves them - a new device cannot feed punches before approval.</div></div><span class="chip" id="devPend">-</span></div>
  <div class="card" style="margin-top:12px"><div class="ch"><span>Devices</span><button class="btn" data-tab-link="devices">Add device</button></div>
    <div class="cb" style="padding:0"><div class="fbox"><table><thead><tr><th>Device</th><th>Mode</th><th>IP / SN</th><th>Status</th><th>Approval</th><th>Actions</th></tr></thead><tbody id="devRows"></tbody></table></div></div>
  </div>
</div>''')

ends = ["panel-f2", "panel-f3", "panel-f4", "panel-f5", "panel-f6",
        "panel-f7", "panel-f8", "panel-f9", "panel-modules"]
for i, pid in enumerate(["panel-f1", "panel-f2", "panel-f3", "panel-f4",
                         "panel-f5", "panel-f6", "panel-f7", "panel-f8",
                         "panel-f9"]):
    s = replace_panel(s, pid, ends[i], P[i])

open(C, "w", encoding="utf-8", newline="").write(s)
print("[OK] part 1 done: CSS + sidebar + 9 real panels (%d -> %d bytes)"
      % (orig_len, len(s)))
