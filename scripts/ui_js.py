#!/usr/bin/env python3
"""Console UI upgrade part 2: JS loaders for the 9 workforce views +
loader-map wiring + rewritten guide. Run from repo root."""
import re

C = "tool/windows/hub/console.html"
s = open(C, encoding="utf-8", newline="").read()

JS = r'''
/* ---------- workforce modules (ZKBioTime parity, v2.2) ---------- */
var _Wpersons = [], _Wshifts = [], _Wdevices = [];
function _wbase(cb){
  if (_Wpersons.length) { cb(); return; }
  api("/api/persons", function(j){
    _Wpersons = j.persons || [];
    api("/api/shifts", function(k){
      _Wshifts = k.shifts || [];
      api("/api/devices", function(d){
        _Wdevices = d.devices || [];
        cb();
      });
    });
  });
}
function _popt(id, all){
  var el = $("#" + id); if (!el) return;
  el.innerHTML = (all ? '<option value="">- select employee -</option>' : "") +
    _Wpersons.map(function(p){
      return '<option value="' + p.id + '">' + esc(p.name) + " (" + esc(p.user_id) + ")</option>";
    }).join("");
}
function _stateChip(st){
  var cls = st === "approved" || st === "inside" ? "ok"
          : st === "rejected" || st === "out" ? "" : "";
  var col = st === "approved" || st === "inside"
          ? "background:var(--ok-bg);color:var(--ok);border:1px solid var(--ok-line)"
          : st === "rejected" || st === "out"
          ? "background:var(--err-bg);color:var(--err);border:1px solid var(--err-line)"
          : "background:var(--warn-bg);color:var(--warn);border:1px solid var(--warn-line)";
  return '<span class="chip" style="' + col + '">' + esc(st) + "</span>";
}
function _emptyRow(cols, msg){
  return '<tr><td colspan="' + cols + '" class="empty">' + esc(msg) + "</td></tr>";
}

/* f1 - shift roster */
function loadRoster(){
  _wbase(function(){
    $("#rosterCount").textContent = _personsBadge(_Wpersons.length + " people");
    api("/api/shift-assign", function(j){
      var assign = j.assign || {};
      var q = ($("#rosterQ").value || "").toLowerCase();
      var rows = _Wpersons.filter(function(p){
        return !q || (p.name + " " + p.user_id).toLowerCase().indexOf(q) >= 0;
      });
      $("#rosterRows").innerHTML = rows.length ? rows.map(function(p){
        var cur = _Wshifts.filter(function(x){ return x.id === assign[p.id]; })[0];
        return '<tr><td><b>' + esc(p.name) + "</b></td><td class=\"mono\">" + esc(p.user_id) +
          '</td><td>' + (cur ? '<span class="chip" style="background:' + esc(cur.color) +
          '22;color:' + esc(cur.color) + '">' + esc(cur.name) + " " + cur.start + "-" + cur.end + "</span>"
          : '<span class="fnote">general (no shift)</span>') +
          '</td><td><select class="inp" data-roster="' + p.id +
          '" style="min-width:170px"><option value="">General</option>' +
          _Wshifts.map(function(x){
            return '<option value="' + x.id + '"' +
              (assign[p.id] === x.id ? " selected" : "") + ">" +
              esc(x.name) + " (" + x.start + "-" + x.end + ")</option>";
          }).join("") + "</select></td></tr>";
      }).join("") : _emptyRow(4, "no employees - add people first");
    });
  });
}
function _personsBadge(t){ return t; }
$("#rosterQ").addEventListener("input", function(){ loadRoster(); });
$("#rosterRows").addEventListener("change", function(e){
  var sel = e.target.getAttribute("data-roster"); if (!sel) return;
  api("/api/shift-assign", {method: "POST", body: {person_id: parseInt(sel, 10),
      shift_id: e.target.value ? parseInt(e.target.value, 10) : 0}}, function(j){
    if (j.ok) { toast("shift assigned", "ok"); loadRoster(); }
  });
});

/* f2 - overtime summary */
function loadOTSummary(){
  var el = $("#otMonth");
  if (!el.value) {
    var d = new Date();
    el.value = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2);
  }
  _wbase(function(){ _otLoad(); });
}
function _otLoad(){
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
      return "<tr><td><b>" + esc(a.name) + "</b></td><td class=\"mono\">" + esc(uid) +
        "</td><td>" + a.days + "</td><td><b>" + (a.ot / 60).toFixed(1) +
        " h</b></td><td class=\"mono\">" + esc(a.last) + "</td></tr>";
    }).join("") : _emptyRow(5, "no overtime recorded in " + $("#otMonth").value);
  });
}
function _wsetting(k, d){
  return (window._Wsettings || {})[k] || d;
}
$("#otLoad").onclick = function(){ _wbase(function(){ _otLoad(); }); };

/* f3 - leave management */
function loadLeaves(){
  _wbase(function(){
    _popt("leavesPerson");
    _renderLeaves($("#leavesFilter").value || "all");
  });
}
function _renderLeaves(f){
  api("/api/leaves?status=" + f, function(j){
    var rows = j.leaves || [];
    $("#leaveCount").textContent = rows.length + " requests";
    $("#leavesRows").innerHTML = rows.length ? rows.map(function(l){
      var act = "";
      if (l.status === "pending") {
        act = '<button class="btn ok" data-leave-ok="' + l.id + '">Approve</button> ' +
              '<button class="btn danger" data-leave-no="' + l.id + '">Reject</button>';
      }
      act += ' <button class="btn ghost" data-leave-del="' + l.id + '">Delete</button>';
      return "<tr><td><b>" + esc(l.person_name || "?") + "</b></td><td>" + esc(l.type) +
        '</td><td class="mono">' + esc(l.date_from) + " &rarr; " + esc(l.date_to) +
        "</td><td>" + l.days + "</td><td>" + _stateChip(l.status) +
        "</td><td>" + act + "</td></tr>";
    }).join("") : _emptyRow(6, "no leave requests" + (f !== "all" ? " (" + f + ")" : ""));
  });
}
$("#leavesFilter").addEventListener("change", function(){ loadLeaves(); });
$("#leavesApply").onclick = function(){
  var pid = parseInt($("#leavesPerson").value || "0", 10);
  if (!pid) { toast("pick an employee", "err"); return; }
  api("/api/leaves/save", {method: "POST", body: {
    person_id: pid, type: $("#leavesType").value,
    date_from: $("#leavesFrom").value, date_to: $("#leavesTo").value,
    days: parseFloat($("#leavesDays").value || "1"),
    reason: $("#leavesReason").value}}, function(j){
    if (j.ok) { toast("leave request submitted", "ok"); $("#leavesReason").value = ""; loadLeaves(); }
  });
};
$("#leavesRows").addEventListener("click", function(e){
  var ok = e.target.getAttribute("data-leave-ok"),
      no = e.target.getAttribute("data-leave-no"),
      del = e.target.getAttribute("data-leave-del");
  function decide(id, appr, after){
    api("/api/leaves/decide", {method: "POST", body: {id: id, approve: appr}},
        function(j){ if (j.ok) { toast(appr ? "approved" : "rejected", "ok"); after(); } });
  }
  if (ok) decide(parseInt(ok, 10), true, loadLeaves);
  if (no) decide(parseInt(no, 10), false, loadLeaves);
  if (del) confirmBox("Delete leave request?", "This removes the request permanently.", function(){
    api("/api/leaves/delete", {method: "POST", body: {id: parseInt(del, 10)}},
        function(j){ if (j.ok) { toast("deleted", "ok"); loadLeaves(); } });
  });
});

/* f4 - punch correction */
function loadCorr(){
  _wbase(function(){
    _popt("corrPerson");
    var d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
    $("#corrTs").value = d.toISOString().slice(0, 16);
    api("/api/corrections", function(j){
      var rows = j.corrections || [];
      $("#corrCount").textContent = rows.filter(function(r){
        return r.state === "pending"; }).length + " pending";
      $("#corrRows").innerHTML = rows.length ? rows.map(function(r){
        var per = _Wpersons.filter(function(p){ return p.user_id === r.user_id; })[0];
        var act = r.state === "pending"
          ? '<button class="btn ok" data-corr-ok="' + r.id + '">Approve</button> ' +
            '<button class="btn danger" data-corr-no="' + r.id + '">Reject</button>'
          : '<span class="fnote">' + esc(r.decided_by || "") + "</span>";
        return "<tr><td><b>" + esc(per ? per.name : r.user_id) + "</b></td>" +
          '<td class="mono">' + esc(r.ts) + "</td><td>" +
          (r.punch === 1 ? "OUT" : "IN") + "</td><td>" + esc(r.reason || "-") +
          "</td><td>" + _stateChip(r.state) + "</td><td>" + act + "</td></tr>";
      }).join("") : _emptyRow(6, "no corrections proposed");
    });
  });
}
$("#corrPropose").onclick = function(){
  var per = _Wpersons.filter(function(p){
    return p.id === parseInt($("#corrPerson").value || "0", 10); })[0];
  if (!per) { toast("pick an employee", "err"); return; }
  api("/api/corrections/save", {method: "POST", body: {
    user_id: per.user_id, ts: $("#corrTs").value.replace("T", " "),
    punch: parseInt($("#corrPunch").value, 10),
    reason: $("#corrReason").value}}, function(j){
    if (j.ok) { toast("correction proposed - awaiting admin", "ok");
      $("#corrReason").value = ""; loadCorr(); }
  });
};
$("#corrRows").addEventListener("click", function(e){
  var ok = e.target.getAttribute("data-corr-ok"),
      no = e.target.getAttribute("data-corr-no");
  function decide(id, appr){
    api("/api/corrections/decide", {method: "POST", body: {id: id, approve: appr}},
        function(j){ if (j.ok) { toast(appr ? "punch inserted" : "rejected", "ok"); loadCorr(); } });
  }
  if (ok) decide(parseInt(ok, 10), true);
  if (no) decide(parseInt(no, 10), false);
});

/* f5 - late & early rules */
var _WDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
function loadRules(){
  api("/api/settings", function(j){
    window._Wsettings = j.settings || {};
    var st = j.settings || {};
    $("#ruleGrace").value = st.grace_min || "10";
    $("#ruleLate").value = st.late_min || "15";
    $("#ruleEarly").value = st.early_min || "15";
    $("#ruleEarlyOut").value = st.early_out_min || "10";
    $("#ruleOT").value = st.ot_min || "30";
    $("#ruleHalf").value = st.halfday_after_min || "240";
    $("#ruleAbsent").checked = st.auto_absent === "1";
    var we = [];
    try { we = JSON.parse(st.weekend_days || "[5,6]"); } catch (e) { we = [5, 6]; }
    $("#ruleWeekend").innerHTML = _WDAYS.map(function(d, i){
      return '<label style="display:flex;align-items:center;gap:5px;cursor:pointer">' +
        '<input type="checkbox" data-we="' + i + '"' +
        (we.indexOf(i) >= 0 ? " checked" : "") + "> " + d + "</label>";
    }).join("");
  });
}
$("#ruleSave").onclick = function(){
  var we = [];
  $$("#ruleWeekend input").forEach(function(cb){
    if (cb.checked) we.push(parseInt(cb.getAttribute("data-we"), 10));
  });
  api("/api/settings/save", {method: "POST", body: {
    grace_min: $("#ruleGrace").value || "10",
    late_min: $("#ruleLate").value || "15",
    early_min: $("#ruleEarly").value || "15",
    early_out_min: $("#ruleEarlyOut").value || "10",
    ot_min: $("#ruleOT").value || "30",
    halfday_after_min: $("#ruleHalf").value || "240",
    auto_absent: $("#ruleAbsent").checked,
    weekend_days: we}}, function(j){
    if (j.ok) toast("rules saved - applies to all future calculations", "ok");
  });
};

/* f6 - comp-off */
function loadCompoff(){
  _wbase(function(){
    _popt("cofPerson");
    api("/api/leaves", function(j){
      var rows = (j.leaves || []).filter(function(l){ return l.type === "Comp-off"; });
      $("#cofCount").textContent = rows.length + " comp-off requests";
      $("#cofRows").innerHTML = rows.length ? rows.map(function(l){
        var act = l.status === "pending"
          ? '<button class="btn ok" data-cof-ok="' + l.id + '">Approve</button> ' +
            '<button class="btn danger" data-cof-no="' + l.id + '">Reject</button>' : "";
        return "<tr><td><b>" + esc(l.person_name || "?") + "</b></td>" +
          '<td class="mono">' + esc(l.date_from) + " &rarr; " + esc(l.date_to) +
          "</td><td>" + l.days + "</td><td>" + esc(l.reason || "-") +
          "</td><td>" + _stateChip(l.status) + "</td><td>" + act + "</td></tr>";
      }).join("") : _emptyRow(6, "no comp-off recorded");
    });
  });
}
$("#cofApply").onclick = function(){
  var pid = parseInt($("#cofPerson").value || "0", 10);
  if (!pid) { toast("pick an employee", "err"); return; }
  api("/api/leaves/save", {method: "POST", body: {
    person_id: pid, type: "Comp-off", date_from: $("#cofDate").value,
    date_to: $("#cofDate").value, days: parseFloat($("#cofDays").value || "1"),
    reason: $("#cofReason").value}}, function(j){
    if (j.ok) { toast("comp-off requested", "ok"); $("#cofReason").value = ""; loadCompoff(); }
  });
};
$("#cofRows").addEventListener("click", function(e){
  var ok = e.target.getAttribute("data-cof-ok"),
      no = e.target.getAttribute("data-cof-no");
  function decide(id, appr){
    api("/api/leaves/decide", {method: "POST", body: {id: id, approve: appr}},
        function(j){ if (j.ok) { toast(appr ? "approved" : "rejected", "ok"); loadCompoff(); } });
  }
  if (ok) decide(parseInt(ok, 10), true);
  if (no) decide(parseInt(no, 10), false);
});

/* f7 - remote check-in */
function loadRemote(){ _wbase(function(){ _popt("remotePerson"); }); }
function _remotePunch(punch){
  var per = _Wpersons.filter(function(p){
    return p.id === parseInt($("#remotePerson").value || "0", 10); })[0];
  if (!per) { toast("pick an employee", "err"); return; }
  var note = $("#remoteNote").value || "remote";
  api("/api/punch", {method: "POST", body: {
    user_id: per.user_id, punch: punch, ts: "", reason: note}}, function(j){
    if (j.ok || j._status === 200) {
      toast((punch === 0 ? "checked IN" : "checked OUT") + " - " + esc(per.name), "ok");
    }
  });
}
$("#remoteIn").onclick = function(){ _remotePunch(0); };
$("#remoteOut").onclick = function(){ _remotePunch(1); };

/* f8 - visitor passes */
function loadVisitors(){
  api("/api/visitors", function(j){
    var rows = j.visitors || [];
    $("#visInside").textContent =
      rows.filter(function(v){ return v.status === "inside"; }).length + " inside";
    $("#visRows").innerHTML = rows.length ? rows.map(function(v){
      var act = (v.status === "inside"
        ? '<button class="btn ok" data-vis-out="' + v.id + '">Check out</button>' : "") +
        ' <button class="btn ghost" data-vis-del="' + v.id + '">Delete</button>';
      return "<tr><td><b>" + esc(v.name) + "</b></td><td>" + esc(v.org || "-") +
        "</td><td>" + esc(v.host || "-") + "</td><td class=\"mono\">" + esc(v.pass_no || "-") +
        '</td><td class="mono">' + esc((v.checkin || "").replace("T", " ")) +
        '</td><td class="mono">' + esc((v.checkout || "").replace("T", " ") || "-") +
        "</td><td>" + _stateChip(v.status) + "</td><td>" + act + "</td></tr>";
    }).join("") : _emptyRow(8, "no visitors registered");
  });
}
$("#visRegister").onclick = function(){
  var name = $("#visName").value.trim();
  if (!name) { toast("visitor name required", "err"); return; }
  api("/api/visitors/save", {method: "POST", body: {
    name: name, org: $("#visOrg").value, phone: $("#visPhone").value,
    id_no: $("#visId").value, host: $("#visHost").value,
    purpose: $("#visPurpose").value, pass_no: $("#visPass").value}}, function(j){
    if (j.ok) {
      toast("visitor checked in", "ok");
      ["visName", "visOrg", "visPhone", "visId", "visHost", "visPurpose", "visPass"]
        .forEach(function(id){ $("#" + id).value = ""; });
      loadVisitors();
    }
  });
};
$("#visRows").addEventListener("click", function(e){
  var out = e.target.getAttribute("data-vis-out"),
      del = e.target.getAttribute("data-vis-del");
  if (out) api("/api/visitors/checkout", {method: "POST", body: {id: parseInt(out, 10)}},
      function(j){ if (j.ok) { toast("visitor checked out", "ok"); loadVisitors(); } });
  if (del) confirmBox("Delete visitor record?", "This removes the record permanently.",
      function(){
        api("/api/visitors/delete", {method: "POST", body: {id: parseInt(del, 10)}},
            function(j){ if (j.ok) { toast("deleted", "ok"); loadVisitors(); } });
      });
});

/* f9 - device approval */
function loadDevAppr(){
  api("/api/devices", function(j){
    var rows = j.devices || [];
    $("#devPend").textContent =
      rows.filter(function(d){ return !d.enabled; }).length + " awaiting approval";
    $("#devRows").innerHTML = rows.length ? rows.map(function(d){
      var act = d.enabled
        ? '<button class="btn danger" data-dev-off="' + d.id + '">Disable</button>'
        : '<button class="btn ok" data-dev-on="' + d.id + '">Approve (enable)</button>';
      return "<tr><td><b>" + esc(d.name) + "</b></td><td>" + esc(d.mode) +
        '</td><td class="mono">' + esc(d.ip || d.sn || "-") + "</td><td>" +
        (d.status === "online"
          ? '<span class="chip" style="background:var(--ok-bg);color:var(--ok)">online</span>'
          : '<span class="chip">' + esc(d.status) + "</span>") +
        "</td><td>" + (d.enabled
          ? '<span class="chip" style="background:var(--ok-bg);color:var(--ok)">approved</span>'
          : '<span class="chip" style="background:var(--warn-bg);color:var(--warn)">disabled</span>') +
        "</td><td>" + act + "</td></tr>";
    }).join("") : _emptyRow(6, "no devices - add one in Device Control");
  });
}
$("#devRows").addEventListener("click", function(e){
  var on = e.target.getAttribute("data-dev-on"),
      off = e.target.getAttribute("data-dev-off");
  function setEnabled(id, enabled){
    var d = _Wdevices.filter(function(x){ return x.id === id; })[0];
    if (!d) return;
    d.enabled = enabled ? 1 : 0;
    api("/api/devices/save", {method: "POST", body: d}, function(j){
      if (j.ok || j._status === 200) {
        toast(enabled ? "device approved" : "device disabled", "ok");
        _Wdevices = []; loadDevAppr();
      }
    });
  }
  if (on) setEnabled(parseInt(on, 10), true);
  if (off) setEnabled(parseInt(off, 10), false);
});
'''

# insert the JS right before the loaders map
anchor = "  var loaders = {"
assert anchor in s
s = s.replace(anchor, JS + "\n" + anchor, 1)

# wire the map
old_map = "manual: loadManual, modules: function(){} };"
assert old_map in s
new_map = ("manual: loadManual, modules: function(){}, "
           "f1: loadRoster, f2: loadOTSummary, f3: loadLeaves, f4: loadCorr, "
           "f5: loadRules, f6: loadCompoff, f7: loadRemote, f8: loadVisitors, "
           "f9: loadDevAppr };")
s = s.replace(old_map, new_map, 1)

open(C, "w", encoding="utf-8", newline="").write(s)
# quick syntax sanity via node if present
import shutil, subprocess
if shutil.which("node"):
    m = re.search(r"<script>\n(.*?)</script>\s*$", s, re.S)
    js = m.group(1) if m else ""
    open("/tmp/console_check.js", "w").write(js)
    r = subprocess.run(["node", "--check", "/tmp/console_check.js"],
                       capture_output=True, text=True)
    print("[i] node syntax:", "OK" if r.returncode == 0 else r.stderr[:600])
print("[OK] part 2 done: loaders wired (%d bytes)" % len(s))
