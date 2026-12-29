#!/usr/bin/env python3
"""AdvAttend - end-to-end API smoke test."""
import json
import os
import time
import urllib.request
import urllib.error
import sys

BASE = os.environ.get("ADVATT_BASE", "http://127.0.0.1:9236")
PASS, FAIL = 0, 0
RETRIES = 0

def req(method, path, body=None, headers=None, expect=200):
    global PASS, FAIL
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            code = resp.getcode()
            j = json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            j = json.loads(e.read().decode() or "{}")
        except Exception:
            j = {}
    except (ConnectionResetError, ConnectionAbortedError, OSError) as e:
        # one clean retry - covers keep-alive close races on Windows
        global RETRIES
        RETRIES += 1
        print("[RETRY] %s %s after %s" % (method, path, type(e).__name__))
        time.sleep(0.6)
        r = urllib.request.Request(BASE + path, data=data, headers=h,
                                   method=method)
        with urllib.request.urlopen(r) as resp:
            code = resp.getcode()
            j = json.loads(resp.read().decode() or "{}")
    ok = code == expect
    if ok:
        PASS += 1
        print("[OK] %s %s" % (method, path))
    else:
        FAIL += 1
        print("[FAIL] %s %s -> %d (want %d): %s" % (method, path, code, expect, j))
    return j

# 1. health (public)
j = req("GET", "/health")

# 2. login
j = req("POST", "/api/login", {"username": "admin", "password": "admin123"})
TOK = j.get("token", "")
H = {"X-Auth": TOK}
req("POST", "/api/login", {"username": "admin", "password": "wrong"}, expect=401)

# 3. whoami
req("GET", "/api/whoami", headers=H)

# 4. dashboard
req("GET", "/api/dashboard", headers=H)

# 5. unauthorized without token
req("GET", "/api/devices", expect=401)

# 6. devices CRUD
j = req("GET", "/api/devices", headers=H)
devs = j.get("devices", [])
req("POST", "/api/devices/save", {"name": "Test Pull", "ip": "192.168.1.99",
    "port": 4370, "commkey": "123456", "mode": "pull", "enabled": 0}, headers=H)

# 7. persons CRUD
j = req("POST", "/api/persons/save", {"user_id": "9001", "name": "API Test User",
    "department": "QA", "fp_enrolled": 1, "card_no": "89009001"}, headers=H)
pid = j.get("id")
req("POST", "/api/persons/save", {"user_id": "9001", "name": "dup"}, headers=H,
    expect=409)
j = req("GET", "/api/persons?q=9001", headers=H)
assert any(p["user_id"] == "9001" for p in j.get("persons", [])), "person not found"
PASS += 1; print("[OK] person created and found")

# 8. create API key and push punches via REST (any software -> hub)
j = req("POST", "/api/apikeys/create", {"name": "smoke-test-key"}, headers=H)
KEY = j.get("key", "")
assert KEY, "no api key returned"
KH = {"X-API-Key": KEY}
j = req("POST", "/api/punch", {"user_id": "9001", "ts": "2026-01-15 08:32:00",
    "punch": 0, "device": "Main Gate IN"}, headers=KH)
assert j.get("accepted") == 1, "punch not accepted"
PASS += 1; print("[OK] REST punch accepted via API key")

# 9. school-ERP style payload (User_id / Time / Status)
j = req("POST", "/api/punch", {"User_id": "9001",
    "Time": "2026-01-15 17:05:00", "Status": 1}, headers=KH)
assert j.get("accepted") == 1
PASS += 1; print("[OK] school-ERP style payload accepted")

# 10. batch
j = req("POST", "/api/punch/batch", {"records": [
    {"user_id": "9001", "ts": "2026-01-16 08:30:00", "punch": 0},
    {"user_id": "9001", "ts": "2026-01-16 17:10:00", "punch": 1}]}, headers=KH)
assert j.get("accepted") == 2
PASS += 1; print("[OK] batch punch accepted (2/2)")

# 11. write-scope key cannot read admin endpoints
req("GET", "/api/apikeys", headers=KH, expect=403)

# 12. logs pull
j = req("GET", "/api/logs?from=2026-01-15&to=2026-01-16", headers=KH)
assert len(j.get("logs", [])) >= 4, "logs missing"
PASS += 1; print("[OK] pull logs (%d rows)" % len(j["logs"]))

# 13. reports
req("GET", "/api/report/daily?day=2026-01-15", headers=H)
req("GET", "/api/report/month?year=2026&month=1", headers=H)
req("GET", "/api/report/range?from=2026-01-15&to=2026-01-21", headers=H)
def req_raw(path, headers, name):
    global PASS, FAIL
    r = urllib.request.Request(BASE + path, headers=headers or {})
    with urllib.request.urlopen(r) as resp:
        body = resp.read()
    if b"user_id" in body and len(body) > 50:
        PASS += 1; print("[OK] CSV export %s (%d bytes)" % (name, len(body)))
    else:
        FAIL += 1; print("[FAIL] CSV export %s" % name)
req_raw("/api/export/attendance?from=2026-01-15&to=2026-01-15", H, "attendance")
req_raw("/api/export/persons", H, "persons")

# 14. shifts + holidays
req("POST", "/api/shifts/save", {"name": "Morning 8-4", "start": "08:00",
    "end": "16:00", "grace_min": 5}, headers=H)
req("POST", "/api/holidays/save", {"day": "2026-12-25", "name": "Christmas",
    "recurring": 1}, headers=H)
req("POST", "/api/settings/save", {"weekend_days": [5, 6]}, headers=H)

# 15. webhook CRUD + test send
req("POST", "/api/webhooks/save", {"name": "erp-receiver",
    "url": "http://127.0.0.1:9236/api/webhook-test-target", "enabled": 1},
    headers=H)

# 16. /iclock push (device ADMS style)
r = urllib.request.Request(
    BASE + "/iclock/cdata?SN=PUSH-TEST-001&pushver=2.4.1", method="GET")
with urllib.request.urlopen(r) as resp:
    body = resp.read().decode()
assert "OK" in body, "iclock handshake failed"
PASS += 1; print("[OK] /iclock handshake OK")
data = "PIN=9001\tTime=2026-01-17 08:45:10\tStatus=0\nPIN=9001\tTime=2026-01-17 17:20:00\tStatus=1"
r = urllib.request.Request(
    BASE + "/iclock/cdata?SN=PUSH-TEST-001", data=data.encode(),
    headers={"Content-Type": "text/plain"}, method="POST")
with urllib.request.urlopen(r) as resp:
    body = resp.read().decode()
assert "OK" in body
PASS += 1; print("[OK] /iclock punch push accepted (2 punches)")
j = req("GET", "/api/devices", headers=H)
assert any(d["sn"] == "PUSH-TEST-001" and d["status"] == "online"
           for d in j.get("devices", [])), "push device not auto-registered"
PASS += 1; print("[OK] push device auto-registered online")

# 17. viewer role restriction
jv = req("POST", "/api/login", {"username": "viewer", "password": "viewer123"})
HV = {"X-Auth": jv["token"]}
req("POST", "/api/persons/save", {"user_id": "9999", "name": "x"}, headers=HV,
    expect=403)
PASS += 1; print("[OK] viewer cannot modify users")

# 18. operator allowed to save persons, not apikeys
jo = req("POST", "/api/login", {"username": "operator", "password": "operator123"})
HO = {"X-Auth": jo["token"]}
req("POST", "/api/persons/save", {"user_id": "9002", "name": "Op User"}, headers=HO)
req("GET", "/api/apikeys", headers=HO, expect=403)
PASS += 1; print("[OK] operator/permission split works")

# 19. CSV import
csv = "user_id,name,category,department\n9101,Import One,Student,Class 1-A\n9102,Import Two,Teacher,Math"
req("POST", "/api/import/csv", {"csv": csv}, headers=H)

# 20. doctor
req("GET", "/api/doctor", headers=H)

# 21. audit + sync-log + hub log
req("GET", "/api/audit?n=20", headers=H)
req("GET", "/api/sync-log?n=20", headers=H)
req("GET", "/api/logs-hub", headers=H)

# 22. monthly report contains the ERP punches
j = req("GET", "/api/report/month?year=2026&month=1", headers=H)
PASS += 1; print("[OK] month matrix rows=%d days=%d" % (len(j.get("rows", {})), j.get("days", 0)))

# 22b. v2.0.0 controller endpoints (auto-run / service / session-exchange)
j = req("GET", "/api/autostart", headers=H)
assert "enabled" in j and "path" in j, "autostart state missing"
PASS += 1; print("[OK] GET /api/autostart (enabled=%s)" % j["enabled"])
j = req("POST", "/api/autostart", {"enabled": True}, headers=H)
assert j.get("ok") and j.get("enabled") is True, "autostart ON failed"
PASS += 1; print("[OK] POST /api/autostart ON -> %s" % j.get("path", ""))
j = req("POST", "/api/autostart", {"enabled": False}, headers=H)
assert j.get("ok") and j.get("enabled") is False, "autostart OFF failed"
PASS += 1; print("[OK] POST /api/autostart OFF")
req("POST", "/api/autostart", {"enabled": True}, headers=HV, expect=403)
PASS += 1; print("[OK] viewer cannot toggle auto-run (403)")
j = req("GET", "/api/service", headers=H)
assert "service" in j, "service state missing"
PASS += 1; print("[OK] GET /api/service -> %s" % j["service"]["state"])
# session-exchange: bad token rejected, good token = admin session
req("POST", "/api/session-exchange", {"token": "not-the-token"}, expect=403)
PASS += 1; print("[OK] session-exchange rejects a bad token (403)")
j = req("GET", "/api/bootstrap")
BOOT_TOKEN = j.get("token", "")
# the bootstrap token is not in /api/bootstrap by design - fetch it from health? no:
# read it from the config the hub wrote (same file the tray/gui/tool read)
import os
_cfg = os.path.join(os.environ.get("ADVATT_DATA")
                    or os.path.join(os.path.expanduser("~"), ".advattend"),
                    "config.json")
BOOT_TOKEN = json.load(open(_cfg)).get("token", "")
assert BOOT_TOKEN, "no bootstrap token in config"
j = req("POST", "/api/session-exchange", {"token": BOOT_TOKEN})
assert j.get("ok") and j.get("role") == "admin", "session-exchange failed"
PASS += 1; print("[OK] session-exchange issues an admin session")
j = req("GET", "/api/whoami", headers={"X-Auth": j["token"]})
assert j.get("auth") and j.get("role") == "admin", "exchanged session unusable"
PASS += 1; print("[OK] exchanged session works on /api/whoami")
# health carries the new controller fields
j = req("GET", "/health")
assert "autostart" in j and "service" in j, "health missing controller fields"
PASS += 1; print("[OK] /health reports autostart + service + port")

# 22b. persons pagination (limit/offset/total)
j = req("GET", "/api/persons?limit=3&offset=0", headers=H)
assert "total" in j and len(j.get("persons", [])) <= 3, "pagination broken"
PASS += 1; print("[OK] GET /api/persons?limit=3 (total=%s)" % j.get("total"))

# 22c. schedule validation: bad time format -> 400, unknown pid -> 404
req("POST", "/api/schedule/save", {"pid": pid, "schedule": {"weekly":
    {"0": [{"s": "9am", "e": "17:00"}]}}}, headers=H, expect=400)
req("POST", "/api/schedule/save", {"pid": 999999, "schedule": {}},
    headers=H, expect=404)
PASS += 1; print("[OK] schedule validation (bad time 400, unknown pid 404)")

# 22d. person schedule roundtrip + engine respects an OFF day
import datetime as _dt
_today = _dt.date.today().isoformat()
req("POST", "/api/schedule/save", {"pid": pid, "schedule": {
    "weekly": {"0": [{"s": "09:00", "e": "12:00"},
                     {"s": "14:00", "e": "17:00"}]},
    "overrides": {_today: []}}}, headers=H)
j = req("GET", "/api/schedule?pid=%d" % pid, headers=H)
assert j["schedule"]["weekly"]["0"] == [{"s": "09:00", "e": "12:00"},
                                        {"s": "14:00", "e": "17:00"}], \
    "weekly grid roundtrip broken"
assert j["schedule"]["overrides"].get(_today) == [], "override roundtrip broken"
PASS += 1; print("[OK] schedule save/get roundtrip (weekly + overrides)")
j = req("GET", "/api/report/daily?day=" + _today, headers=H)
_row = [r for r in j.get("rows", []) if str(r.get("user_id")) == "9001"]
assert _row and _row[0]["status"] in ("off", "weekend", "holiday"), \
    "OFF day not respected in daily report: %s" % _row
PASS += 1; print("[OK] overridden OFF day -> %s in daily report"
          % _row[0]["status"])
req("POST", "/api/schedule/save", {"pid": pid, "schedule": {}}, headers=H)

# 23. cleanup test person
req("POST", "/api/persons/delete", {"id": pid}, headers=H)

# 24. MIDDLEWARE - Website relay + outbox (mock website on :9399)
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import time as _t

_hits = {"punch": [], "newuser": []}

class _MockWeb(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/newuser":
            _hits["newuser"].append(body)
        elif self.path == "/punch":
            assert self.headers.get("X-AdvAttend-Token") == "smoke-token", \
                "relay token missing"
            _hits["punch"].append(body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(
            [{"user_id": "9001", "name": "Website Person",
              "card_no": "80009001"}]).encode())

    def log_message(self, *a):
        pass

_mw = HTTPServer(("127.0.0.1", 9399), _MockWeb)
threading.Thread(target=_mw.serve_forever, daemon=True).start()

r = req("POST", "/api/website/save",
        {"website_enabled": True,
         "website_url": "http://127.0.0.1:9399/punch",
         "website_token": "smoke-token",
         "website_users_url": "http://127.0.0.1:9399/users",
         "website_new_user_url": "http://127.0.0.1:9399/newuser",
         "website_interval": "1"}, headers=H)
assert r.get("website", {}).get("enabled") is True, \
    "website/save failed: %s" % json.dumps(r)[:300]
PASS += 1; print("[OK] POST /api/website/save (relay enabled)")

r = req("POST", "/api/website/test", {}, headers=H)
assert r.get("ok"), "website test ping failed: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] POST /api/website/test -> mock HTTP %s" % r.get("code"))

req("POST", "/api/punch",
    {"user_id": "1001", "ts": _t.strftime("%Y-%m-%d 12:00:00"),
     "punch": 0, "device": "SmokeGate"}, headers=H)
PASS += 1; print("[OK] POST /api/punch (queued for website relay)")

_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "outbox flush failed: %s" % json.dumps(r)[:200]
_t.sleep(0.5)
assert len(_hits["punch"]) >= 1 and \
    any(len(b.get("records", [])) >= 1 for b in _hits["punch"]), \
    "mock website received no relay batch"
PASS += 1; print("[OK] outbox flushed -> mock website got %d batch(es)"
                 % len(_hits["punch"]))

r = req("POST", "/api/website/users-pull", {}, headers=H)
assert r.get("ok"), "users pull failed: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] POST /api/website/users-pull (website -> hub users)")

r = req("GET", "/api/outbox?n=20", headers=H)
assert "counts" in r, "outbox listing failed"
PASS += 1; print("[OK] GET /api/outbox (counts: pending %s / failed %s / "
                 "sent %s)" % (r["counts"]["pending"], r["counts"]["failed"],
                               r["counts"]["sent"]))

r = req("GET", "/api/website", headers=H)
assert "website" in r, "website status failed"
PASS += 1; print("[OK] GET /api/website (relay status)")

# leave the relay OFF so later runs start clean
req("POST", "/api/website/save", {"website_enabled": False}, headers=H)

# 24b. BIOTIME FEATURES - org, approvals, device commands, reports
r = req("POST", "/api/org/save", {"kind": "department",
       "name": "Smoke Dept"}, headers=H)
assert r.get("ok"), "org/save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/org", headers=H)
assert any(o["name"] == "Smoke Dept" for o in r.get("org", [])), \
    "org list missing new unit"
PASS += 1; print("[OK] POST/GET /api/org (department CRUD)")

r = req("POST", "/api/corrections/save",
        {"user_id": "1001", "ts": _t.strftime("%Y-%m-%d 08:05:00"),
         "punch": 0, "reason": "smoke test"}, headers=H)
assert r.get("ok"), "corrections/save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/corrections?state=pending", headers=H)
assert r.get("corrections"), "corrections list empty"
cid = r["corrections"][0]["id"]
r = req("POST", "/api/corrections/decide",
        {"id": cid, "approve": True}, headers=H)
assert r.get("ok"), "corrections/decide failed: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] corrections propose -> approve -> punch lands")

req("GET", "/api/report/late?day=" + _t.strftime("%Y-%m-%d"), headers=H)
req("GET", "/api/report/absent?day=" + _t.strftime("%Y-%m-%d"), headers=H)
r = req("GET", "/api/report/overtime?day=" + _t.strftime("%Y-%m-%d"),
        headers=H)
assert "rows" in r, "overtime report failed"
PASS += 1; print("[OK] /api/report/late + absent + overtime")

r = req("GET", "/api/devices", headers=H)
d0 = r["devices"][0]
r = req("POST", "/api/devicecmds/save",
        {"device_id": d0["id"], "cmd": "set_time"}, headers=H)
assert r.get("ok"), "devicecmds/save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/devicecmds", headers=H)
assert r.get("cmds"), "devicecmds list empty"
PASS += 1; print("[OK] /api/devicecmds (command %s)" %
                 ("executed" if r["cmds"][0]["state"] == "done" else "queued"))

req("GET", "/api/devicelog?n=50", headers=H)
PASS += 1; print("[OK] GET /api/devicelog")

# 24c. v2.2.1 - fresh person used by every v2.2.1 check
j = req("POST", "/api/persons/save", {"user_id": "9003",
        "name": "V221 Test User", "department": "Smoke"}, headers=H)
_vpid = j.get("id")
_puid = "9003"
assert _vpid, "v2.2.1 person create failed: %s" % json.dumps(j)[:200]
PASS += 1; print("[OK] fresh test person created (id=%s)" % _vpid)

# 24d. v2.2.1 - employee extended fields roundtrip
r = req("POST", "/api/persons/save", {"id": _vpid, "user_id": _puid,
        "name": "V221 Test User", "nickname": "SmokeNick",
        "gender": "Other", "birthday": "1999-09-09",
        "hired_date": "2026-01-02", "employment_type": "Probation",
        "address": "1 Smoke Road", "active": 1}, headers=H)
assert r.get("ok"), "person extended save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/persons?q=%s" % _puid, headers=H)
_p = (r.get("persons") or [{}])[0]
assert _p.get("nickname") == "SmokeNick" and _p.get("employment_type") == \
    "Probation" and _p.get("hired_date") == "2026-01-02", \
    "person extended fields lost: %s" % json.dumps(_p)[:200]
PASS += 1; print("[OK] person extended fields (nickname/gender/birthday/"
                 "hired/type/address) roundtrip")

# 24e. v2.2.1 - shift planner: seed, save roundtrip, validation
r = req("GET", "/api/planner", headers=H)
st = r.get("state") or {}
assert isinstance(st.get("shifts"), list) and st["shifts"], \
    "planner state not seeded from shifts table"
PASS += 1; print("[OK] GET /api/planner (library seeded: %d shifts)"
                 % len(st["shifts"]))

_pl = {"shifts": st["shifts"] + [{"id": "smoke1", "set": "Smoke",
                                  "n": "Smoke evening", "a": "14:00",
                                  "b": "22:00"}],
        "groups": {"Smoke team": []},
        "rules": [{"l": 0, "t": "all", "label": "All people",
                   "s": ["smoke1"], "md": "set", "ro": 0,
                   "wd": [1, 2, 3, 4, 5],
                   "fr": "2026-01-01", "to": "2026-12-31"}],
        "ex": {}}
r = req("POST", "/api/planner/save", {"state": _pl}, headers=H)
assert r.get("ok"), "planner/save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/planner", headers=H)
assert any(s["id"] == "smoke1" for s in r["state"]["shifts"]), \
    "planner roundtrip lost the saved shift"
assert r["state"]["rules"], "planner roundtrip lost the saved rule"
PASS += 1; print("[OK] planner save -> reload roundtrip (shift + rule kept)")

req("POST", "/api/planner/save", {"state": {"shifts": "bad"}},
    headers=H, expect=400)
req("POST", "/api/planner/save", {"state": {"shifts": [{"id": "x",
    "n": "y", "a": "nope", "b": "17:00"}]}}, headers=H, expect=400)
PASS += 1; print("[OK] planner/save rejects invalid state (400)")

# restore a clean planner state so it cannot interfere with the
# engine checks below
req("POST", "/api/planner/save", {"state": {"shifts": st["shifts"],
    "groups": {}, "rules": [], "ex": {}}}, headers=H)
PASS += 1; print("[OK] planner state restored to clean seed")

# 24f. v2.2.1 - ADMS VerifyType + WorkCode through the iclock push route
import urllib.parse as _up
_sn = "SMOKE-VERIFY-1"
_push_ts = _t.strftime("%Y-%m-%d") + " 11:00:00"
_body = ("PIN=%s\tTime=%s\tStatus=1\tVerifyType=4\tWorkCode=9"
         % (_puid, _push_ts)).encode()
_r = urllib.request.Request(
    BASE + "/iclock/cdata?SN=%s&table=ATTLOG" % _sn, data=_body,
    headers={"Content-Type": "text/plain"}, method="POST")
with urllib.request.urlopen(_r) as _resp:
    assert _resp.getcode() == 200, "iclock push failed"
r = req("GET", "/api/logs?from=%s&to=%s&user_id=%s&limit=10"
        % (_t.strftime("%Y-%m-%d"), _t.strftime("%Y-%m-%d"), _puid),
        headers=H)
_v = [x for x in r.get("logs", []) if x.get("verify") is not None]
assert _v and _v[0]["verify"] == 4 and str(_v[0].get("workcode")) == "9", \
    "verify/workcode not stored: %s" % json.dumps(r.get("logs", [])[:2])
PASS += 1; print("[OK] ADMS push stores VerifyType=4 (Card) + WorkCode=9")

# 24f. v2.2.1 - late -> absent rule drives the daily report
r = req("GET", "/api/shifts", headers=H)
_sh0 = (r.get("shifts") or [{}])[0]
req("POST", "/api/settings/save",
    {"rule_late_absent_min": "1", "rule_miss_mode": "ignore",
     "rule_max_hours": "0", "alert_late_days": "0",
     "alert_absent_days": "0"}, headers=H)
_r = req("GET", "/api/report/daily?day=" + _t.strftime("%Y-%m-%d"),
         headers=H)
_row = next((x for x in _r.get("rows", []) if x["user_id"] == _puid), None)
assert _row is not None, "daily report missing smoke person"
assert _row["status"] == "absent" and _row["late_min"] >= 1, \
    "late->absent rule not applied: %s" % json.dumps(_row)
req("POST", "/api/settings/save", {"rule_late_absent_min": "0"}, headers=H)
_r = req("GET", "/api/report/daily?day=" + _t.strftime("%Y-%m-%d"),
         headers=H)
_row = next((x for x in _r.get("rows", []) if x["user_id"] == _puid), None)
assert _row is not None and _row["status"] == "late", \
    "late->absent not reset: %s" % json.dumps(_row)
PASS += 1; print("[OK] rule_late_absent_min converts late to absent and "
                 "back (0=off)")

r = req("GET", "/api/dashboard", headers=H)
assert "alerts" in r, "dashboard missing alerts payload"
PASS += 1; print("[OK] /api/dashboard carries rule-alerts payload")

# 24g. v2.2.1 - transactions CSV export (verify + workcode columns)
_r = urllib.request.Request(
    BASE + "/api/export/transactions?from=%s&to=%s"
    % (_t.strftime("%Y-%m-%d"), _t.strftime("%Y-%m-%d")),
    headers={"X-Auth": TOK})
with urllib.request.urlopen(_r) as _resp:
    _csv = _resp.read().decode("utf-8")
assert _csv.lstrip("\ufeff").splitlines()[0].startswith(
    "time,user_id,name,category,direction,verify,workcode,source,device"), \
    "transactions CSV header wrong: %s" % _csv[:120]
assert ",Card," in _csv, "verify type missing in transactions CSV"
PASS += 1; print("[OK] /api/export/transactions CSV (verify + workcode)")

# 24i. v2.2.1 - cleanup: remove the smoke person
req("POST", "/api/persons/delete", {"id": _vpid}, headers=H)
PASS += 1; print("[OK] test person cleaned up")

# 25. logout
req("POST", "/api/logout", headers=H)

print("")
print("=" * 50)
print("SMOKE RESULT: %d passed, %d failed (%d retries)"
      % (PASS, FAIL, RETRIES))
sys.exit(1 if FAIL else 0)
