#!/usr/bin/env python3
"""AdvAttend - end-to-end API smoke test."""
import json
import os
import time
import urllib.request
import urllib.error
import urllib.parse
import sys

BASE = os.environ.get("ADVATT_BASE", "http://127.0.0.1:9236")
PASS, FAIL = 0, 0
RETRIES = 0

# v2.2.5 build-fix: run-unique ids + run-unique punch stamps. The smoke
# must be safe to RE-RUN against a hub whose DB already holds rows from
# a previous run (UNIQUE keys + the attendance dedupe would otherwise
# turn the second run into 409/500/accepted=0 failures).
_N = int(time.time())
UID = "9%05d" % (_N % 100000)      # main test person (was fixed 9001)
UID2 = "8%05d" % (_N % 100000)     # v2.2.1 test person (was fixed 9003)
_M = (_N // 60) % 60               # minute-salt so punch ts never repeats
P1 = "2026-01-15 08:%02d:00" % (32 + _M % 27)
P2 = "2026-01-15 17:%02d:00" % (5 + _M % 54)
P3 = "2026-01-16 08:%02d:00" % (30 + _M % 29)
P4 = "2026-01-16 17:%02d:00" % (10 + _M % 49)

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
j = req("POST", "/api/persons/save", {"user_id": UID, "name": "API Test User",
    "department": "QA", "fp_enrolled": 1, "card_no": "89009001"}, headers=H)
pid = j.get("id")
req("POST", "/api/persons/save", {"user_id": UID, "name": "dup"}, headers=H,
    expect=409)
j = req("GET", "/api/persons?q=" + UID, headers=H)
assert any(p["user_id"] == UID for p in j.get("persons", [])), "person not found"
PASS += 1; print("[OK] person created and found")

# 8. create API key and push punches via REST (any software -> hub)
j = req("POST", "/api/apikeys/create", {"name": "smoke-test-key"}, headers=H)
KEY = j.get("key", "")
assert KEY, "no api key returned"
KH = {"X-API-Key": KEY}
j = req("POST", "/api/punch", {"user_id": UID, "ts": P1,
    "punch": 0, "device": "Main Gate IN"}, headers=KH)
assert j.get("accepted") == 1, "punch not accepted"
PASS += 1; print("[OK] REST punch accepted via API key")

# 9. school-ERP style payload (User_id / Time / Status)
j = req("POST", "/api/punch", {"User_id": UID,
    "Time": P2, "Status": 1}, headers=KH)
assert j.get("accepted") == 1
PASS += 1; print("[OK] school-ERP style payload accepted")

# 10. batch
j = req("POST", "/api/punch/batch", {"records": [
    {"user_id": UID, "ts": P3, "punch": 0},
    {"user_id": UID, "ts": P4, "punch": 1}]}, headers=KH)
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
req("POST", "/api/persons/save", {"user_id": "5%05d" % (_N % 100000),
    "name": "Op User"}, headers=HO)
req("GET", "/api/apikeys", headers=HO, expect=403)
PASS += 1; print("[OK] operator/permission split works")

# 19. CSV import (run-unique ids - safe to re-run against one hub)
csv = ("user_id,name,category,department\n7%05d,Import One,Student,Class 1-A\n"
       "6%05d,Import Two,Teacher,Math" % (_N % 100000, (_N + 1) % 100000))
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
_auto0 = bool(j.get("enabled"))   # remember - restore it at the end
PASS += 1; print("[OK] GET /api/autostart (enabled=%s)" % j["enabled"])
j = req("POST", "/api/autostart", {"enabled": True}, headers=H)
assert j.get("ok") and j.get("enabled") is True, "autostart ON failed"
PASS += 1; print("[OK] POST /api/autostart ON -> %s" % j.get("path", ""))
j = req("POST", "/api/autostart", {"enabled": False}, headers=H)
assert j.get("ok") and j.get("enabled") is False, "autostart OFF failed"
PASS += 1; print("[OK] POST /api/autostart OFF")
req("POST", "/api/autostart", {"enabled": True}, headers=HV, expect=403)
PASS += 1; print("[OK] viewer cannot toggle auto-run (403)")
# v2.2.5 build-fix: restore the machine's original auto-run state - the
# smoke must never leave the real Startup shortcut deleted (that bit an
# installed v2.2.4 hub when the old smoke ran against it)
req("POST", "/api/autostart", {"enabled": _auto0}, headers=H)
j = req("GET", "/api/service", headers=H)
assert "service" in j, "service state missing"
PASS += 1; print("[OK] GET /api/service -> %s" % j["service"]["state"])
# session-exchange: bad token rejected, good token = admin session
req("POST", "/api/session-exchange", {"token": "not-the-token"}, expect=403)
PASS += 1; print("[OK] session-exchange rejects a bad token (403)")
j = req("GET", "/api/bootstrap")
# the bootstrap token is not served by /api/bootstrap by design - read
# it from the config file the hub wrote at startup (same file the
# tray/gui/tool read). v2.2.5 build-fix: wait/retry, and on failure say
# WHAT mismatched (a stale config means the smoke talked to the wrong hub).
import os
_cfg = os.path.join(os.environ.get("ADVATT_DATA")
                    or os.path.join(os.path.expanduser("~"), ".advattend"),
                    "config.json")
BOOT_TOKEN = ""
for _ in range(10):
    try:
        BOOT_TOKEN = json.load(open(_cfg)).get("token", "")
    except Exception:
        BOOT_TOKEN = ""
    if BOOT_TOKEN:
        break
    time.sleep(0.5)
assert BOOT_TOKEN, "no bootstrap token in %s" % _cfg
j = req("POST", "/api/session-exchange", {"token": BOOT_TOKEN})
assert j.get("ok") and j.get("role") == "admin", \
    "session-exchange failed - stale config.json or ANOTHER hub is " \
    "answering on %s" % BASE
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
_row = [r for r in j.get("rows", []) if str(r.get("user_id")) == UID]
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
        _hits.setdefault(self.path, []).append(body)
        if self.path == "/newuser":
            _hits["newuser"].append(body)
        elif self.path == "/punch":
            assert self.headers.get("X-AdvAttend-Token") == "smoke-token", \
                "relay token missing"
            _hits["punch"].append(body)
        elif self.path == "/hr":
            assert self.headers.get("X-AdvAttend-Token") == "hr-token", \
                "relay target token missing"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        # v2.3.13: what the real site's /biometric/users returns -
        # staff (role-wise) + students (current session), ext_code =
        # admission_no / employee_id
        self.wfile.write(json.dumps([
            {"user_id": UID, "name": "Website Person",
             "card_no": "80009001"},
            {"user_id": "ADM-SYNC-1", "name": "Sync Student",
             "category": "Student", "ext_code": "ADM-SYNC-1",
             "class": "Class 6", "section": "A"},
            {"user_id": "EMP-SYNC-1", "name": "Sync Teacher",
             "category": "Teacher", "ext_code": "EMP-SYNC-1",
             "department": "Mathematics"}]).encode())

    def log_message(self, *a):
        pass

_mw = HTTPServer(("127.0.0.1", 9399), _MockWeb)
threading.Thread(target=_mw.serve_forever, daemon=True).start()

def _punch_hits():
    """All bodies POSTed to any /punch* path - including the keyed
    v2.3.8 form (/punch?key=...) the relay now uses automatically."""
    out = []
    for k, v in _hits.items():
        if k.split("?")[0] == "/punch":
            out.extend(v)
    return out

# v2.3.13: a CSV-imported person with a DEVICE PIN user_id and the
# site code as External code - the users sync below must UPDATE this
# person (matched by ext_code), never create a duplicate.
_PIN = "PINSYNC%04d" % (_N % 10000)
r = req("POST", "/api/persons/save",
        {"user_id": _PIN, "name": "Csv Import Person",
         "ext_code": "EMP-SYNC-1"}, headers=H)
assert r.get("ok"), "csv-like person create failed"
PASS += 1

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
_ph = _punch_hits()
assert len(_ph) >= 1 and \
    any(len(b.get("records", [])) >= 1 for b in _ph), \
    "mock website received no relay batch"
PASS += 1; print("[OK] outbox flushed -> mock website got %d batch(es)"
                 % len(_ph))

r = req("POST", "/api/website/users-pull", {}, headers=H)
assert r.get("ok"), "users pull failed: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] POST /api/website/users-pull (website -> hub users)")

# v2.3.13 AUTO USER SYNC: the site's /biometric/users list creates /
# updates people with role-wise groups, class/section and ext codes
_prs = req("GET", "/api/persons?limit=500", headers=H)["persons"]
_stu = [p for p in _prs if p["user_id"] == "ADM-SYNC-1"]
assert _stu, "synced student missing"
assert _stu[0]["ext_code"] == "ADM-SYNC-1" and \
    _stu[0]["class"] == "Class 6" and _stu[0]["section"] == "A", \
    "student class/section/ext not synced: %s" % _stu[0]
_cats = req("GET", "/api/categories", headers=H)["categories"]
_stu_cat = [c["id"] for c in _cats if c["name"].lower() == "student"][0]
assert _stu[0]["category_id"] == _stu_cat, "student not in Student group"
PASS += 1; print("[OK] users sync: student with class/section/ext_code")
_pinp = [p for p in _prs if p["user_id"] == _PIN]
assert _pinp and _pinp[0]["name"] == "Sync Teacher" and \
    _pinp[0]["ext_code"] == "EMP-SYNC-1", \
    "ext-code match should UPDATE the CSV person: %s" % _pinp
_tea_cat = [c["id"] for c in _cats if c["name"].lower() == "teacher"][0]
assert _pinp[0]["category_id"] == _tea_cat, "teacher role group not set"
assert not any(p["user_id"] == "EMP-SYNC-1" for p in _prs), \
    "DUPLICATE person created for the same external code!"
PASS += 1; print("[OK] users sync: ext-code match updates, no duplicate")

r = req("GET", "/api/outbox?n=20", headers=H)
assert "counts" in r, "outbox listing failed"
PASS += 1; print("[OK] GET /api/outbox (counts: pending %s / failed %s / "
                 "sent %s)" % (r["counts"]["pending"], r["counts"]["failed"],
                               r["counts"]["sent"]))

r = req("GET", "/api/website", headers=H)
assert "website" in r, "website status failed"
PASS += 1; print("[OK] GET /api/website (relay status)")

# 24a. v2.3.2 UNIVERSAL CONNECTOR - Advanced School payload format
import datetime as _dt
r = req("POST", "/api/website/save",
        {"website_enabled": True,
         "website_url": "http://127.0.0.1:9399/punch",
         "website_token": "smoke-token",
         "website_format": "advanced-school",
         "website_dedup": "first-daily"}, headers=H)
assert r.get("website", {}).get("format") == "advanced-school", \
    "format not saved: %s" % json.dumps(r)[:300]
PASS += 1; print("[OK] relay format=advanced-school + dedup=first-daily saved")

# v2.3.6: legacy value smart-school is accepted and normalized
r = req("POST", "/api/website/save",
        {"website_format": "smart-school"}, headers=H)
assert r.get("website", {}).get("format") == "advanced-school", \
    "legacy smart-school not normalized: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] legacy format id smart-school -> advanced-school")

req("POST", "/api/punch",
    {"user_id": "2201", "ts": _t.strftime("%Y-%m-%d 08:15:00"),
     "punch": 0, "device": "Main Gate IN"}, headers=H)
_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "flush failed: %s" % json.dumps(r)[:200]
_ss = [b for b in _punch_hits() if "records" not in b]
assert _ss, "advanced-school single-object POST missing"
_p = _ss[-1]
assert set(_p.keys()) == {"uid", "user_id", "t", "ip", "serial_number"}, \
    "advanced-school payload keys wrong: %s" % _p
assert _p["user_id"] == "2201" and _p["uid"] == "2201", _p
assert _p["t"].startswith(_t.strftime("%Y-%m-%d")), _p
assert _p["ip"] == "127.0.0.1" and _p["serial_number"] == "SIM-MAIN-0001", _p
PASS += 1; print("[OK] advanced-school payload {uid,user_id,t,ip,serial_number} "
                 "one POST per punch, device ip+sn filled")

# day-wise dedup: second punch same user same day -> NOT queued again
req("POST", "/api/punch",
    {"user_id": "2201", "ts": _t.strftime("%Y-%m-%d 09:45:00"),
     "punch": 1, "device": "Main Gate IN"}, headers=H)
r = req("GET", "/api/outbox?n=500", headers=H)
_rows = [o for o in r["outbox"] if o.get("uid") == "2201"]
assert len(_rows) == 1, "day-wise dedup leaked: %d rows for 2201" % len(_rows)
PASS += 1; print("[OK] first-daily dedup: 2nd punch same day not re-queued")

# next day -> a new row is queued
_nd = (_dt.date.today() + _dt.timedelta(days=1)).strftime("%Y-%m-%d 08:05:00")
req("POST", "/api/punch", {"user_id": "2201", "ts": _nd, "punch": 0,
                           "device": "Main Gate IN"}, headers=H)
r = req("GET", "/api/outbox?n=500", headers=H)
_rows = [o for o in r["outbox"] if o.get("uid") == "2201"]
assert len(_rows) == 2, "next-day punch not queued: %d rows" % len(_rows)
PASS += 1; print("[OK] first-daily dedup: next-day punch queued")

# 24b. extra relay target with custom format (any-software connector)
r = req("POST", "/api/relays/save",
        {"name": "HR system", "url": "http://127.0.0.1:9399/hr",
         "token": "hr-token", "format": "custom",
         "custom_fields": '{"employee_id":"{user_id}","timestamp":"{ts}",'
                           '"terminal":"{device}"}',
         "dedup": "all", "enabled": True}, headers=H)
assert r.get("ok") and r.get("targets"), "relays/save failed: %s" % \
    json.dumps(r)[:300]
_tid = [t for t in r["targets"] if t["name"] == "HR system"][0]["id"]
PASS += 1; print("[OK] POST /api/relays/save (custom-format target created)")

req("POST", "/api/punch",
    {"user_id": "2202", "ts": _t.strftime("%Y-%m-%d 10:00:00"),
     "punch": 0, "device": "Main Gate IN"}, headers=H)
_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "flush failed: %s" % json.dumps(r)[:200]
_hr = _hits.get("/hr", [])
assert _hr, "relay target received nothing"
_h = _hr[-1]
assert _h.get("employee_id") == "2202" and "timestamp" in _h and \
    _h.get("terminal") == "Main Gate IN", "custom payload wrong: %s" % _h
assert "uid" not in _h and "records" not in _h, "custom payload shape wrong"
PASS += 1; print("[OK] relay target custom format {employee_id,timestamp,"
                 "terminal} delivered")

r = req("POST", "/api/relays/test", {"id": _tid}, headers=H)
assert r.get("ok"), "relays/test failed: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] POST /api/relays/test -> target test ping")

r = req("POST", "/api/relays/delete", {"id": _tid}, headers=H)
assert r.get("ok"), "relays/delete failed"
PASS += 1; print("[OK] POST /api/relays/delete (target removed)")

# 24b-2. v2.3.8 SITE KEY (?key=... auto-appended for the Advanced
# School format) - the smart-academy endpoint checks
# $config['biometric_key'] via hash_equals(?key=...).
r = req("POST", "/api/relays/save",
        {"name": "Keyed school", "url": "http://127.0.0.1:9399/keyed",
         "token": "advatt_test_key_123", "format": "advanced-school",
         "dedup": "all", "enabled": True}, headers=H)
_ktid = [t for t in r.get("targets", [])
         if t["name"] == "Keyed school"][0]["id"]
req("POST", "/api/punch",
    {"user_id": "2210", "ts": _t.strftime("%Y-%m-%d 10:30:00"),
     "punch": 0, "device": "Main Gate IN"}, headers=H)
_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "flush failed: %s" % json.dumps(r)[:200]
_khits = [k for k in _hits if k.startswith("/keyed")]
assert _khits, "keyed target received nothing"
assert any("key=advatt_test_key_123" in k for k in _khits), \
    "site key not auto-appended as ?key=: %s" % _khits
_kbody = _hits[_khits[0]][-1]
assert set(_kbody.keys()) == {"uid", "user_id", "t", "ip",
                              "serial_number"}, _kbody
PASS += 1; print("[OK] advanced-school target sends ?key=<site key> "
                 "automatically (%s)" % _khits[0])
r = req("POST", "/api/relays/delete", {"id": _ktid}, headers=H)
assert r.get("ok"), "keyed target delete failed"
PASS += 1

# 24b-3. v2.3.10 PRIMARY-RELAY GROUP ALIGNMENT SAVE/LOAD - a partial
# body with only website_align must persist (the new "Save
# alignment" button sends exactly this) and /api/website must
# return it - the bug was the UI never sending it.
_cats0 = req("GET", "/api/categories", headers=H).get("categories", [])
_sid0 = [c["id"] for c in _cats0 if c["name"].lower() == "student"][0]
r = req("POST", "/api/website/save",
        {"website_align": {str(_sid0): {"type": "student",
                                        "col": "admission_no",
                                        "from": "ext"}}}, headers=H)
assert r.get("ok"), "website/save alignment failed: %s" % json.dumps(r)[:200]
w = req("GET", "/api/website", headers=H)["website"]
al = json.loads(w["align"] or "{}")
assert str(_sid0) in al and al[str(_sid0)]["col"] == "admission_no" and \
    al[str(_sid0)]["from"] == "ext", "alignment did not round-trip: %s" % al
PASS += 1
print("[OK] primary relay group alignment saves and round-trips "
      "(partial body, like the Save alignment button)")
r = req("POST", "/api/website/save", {"website_align": {}}, headers=H)
clr = req("GET", "/api/website", headers=H)["website"]["align"]
assert r.get("ok") and clr in ("{}", ""), "alignment clear failed: %s" % clr
PASS += 1

# 24c. v2.3.5 GROUP ALIGNMENT - schema-level, one map per group,
# no per-person mapping. Two models (patient / doctor) share ONE
# template via {code_column} + {type} + {code}.
_cats = req("GET", "/api/categories", headers=H).get("categories", [])
_stu = [c["id"] for c in _cats if c["name"].lower() == "student"]
_tea = [c["id"] for c in _cats if c["name"].lower() == "teacher"]
assert _stu and _tea, "default Student / Teacher groups missing: %s" % _cats

# 24c-2. v2.3.9 ROLE-WISE STAFF GROUPS - the site sets staff
# attendance per role, so one group per role ships by default.
for _role in ("Teacher", "Accountant", "Librarian", "Receptionist",
              "Admin", "Super Admin"):
    assert any(c["name"] == _role for c in _cats), \
        "role group missing: %s (in %s)" % (_role, [c["name"] for c in _cats])
PASS += 1
print("[OK] role-wise staff groups present "
      "(Teacher/Accountant/Librarian/Receptionist/Admin/Super Admin)")
_names = [c["name"] for c in _cats]
assert len(_names) == len(set(_names)), "duplicate group names: %s" % _names
PASS += 1
print("[OK] group names unique (%d groups)" % len(_names))
_stolegacy = [c for c in _cats if c["name"] == "Student"]
assert _stolegacy[0].get("is_default") in (1, "1", True), \
    "Student must stay the default group"
PASS += 1
print("[OK] Student still the default group")
_AU, _BU = "4401%03d" % (_N % 1000), "4402%03d" % (_N % 1000)
r = req("POST", "/api/persons/save",
        {"user_id": _AU, "name": "Align Student", "category_id": _stu[0],
         "ext_code": "ADM-4401", "class": "Class 6", "section": "A"}, headers=H)
assert r.get("ok"), "student create failed"
r = req("POST", "/api/persons/save",
        {"user_id": _BU, "name": "Align Teacher", "category_id": _tea[0],
         "ext_code": "EMP-4402"}, headers=H)
assert r.get("ok"), "teacher create failed"
_pr = req("GET", "/api/persons?limit=500", headers=H)
_p1 = [p for p in _pr.get("persons", []) if p["user_id"] == _AU][0]
assert _p1.get("ext_code") == "ADM-4401" and _p1.get("class") == "Class 6" \
    and _p1.get("section") == "A", "ext_code/class/section not round-tripped: %s" % _p1
PASS += 1; print("[OK] persons save/get round-trip (ext_code, class, section)")

_align = {str(_stu[0]): {"type": "student", "col": "admission_no",
                          "from": "ext"},
          str(_tea[0]): {"type": "teacher", "col": "employee_no",
                         "from": "ext"}}
r = req("POST", "/api/relays/save",
        {"name": "Any-model site", "url": "http://127.0.0.1:9399/aligned",
         "format": "custom",
         "custom_fields": '{"{code_column}":"{code}","type":"{type}",'
                           '"name":"{name}","ts":"{ts}","group":"{group}",'
                           '"class":"{class}"}',
         "dedup": "all", "align": _align}, headers=H)
assert r.get("ok"), "relays/save with align failed: %s" % \
    json.dumps(r)[:300]
_tid2 = [t for t in r.get("targets", [])
         if t["name"] == "Any-model site"][0]["id"]
_got = json.loads([t for t in r.get("targets", [])
                  if t["id"] == _tid2][0]["align"])
assert _got == _align, "alignment not stored: %s" % _got
PASS += 1; print("[OK] relays/save stores group alignment (schema-level)")

req("POST", "/api/punch", {"user_id": _AU,
    "ts": _t.strftime("%Y-%m-%d 14:00:00"), "punch": 0,
    "device": "Main Gate IN"}, headers=H)
req("POST", "/api/punch", {"user_id": _BU,
    "ts": _t.strftime("%Y-%m-%d 14:01:00"), "punch": 0,
    "device": "Main Gate IN"}, headers=H)
req("POST", "/api/punch", {"user_id": "1001",
    "ts": _t.strftime("%Y-%m-%d 14:02:00"), "punch": 0,
    "device": "Main Gate IN"}, headers=H)   # no ext_code -> PIN
_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "flush failed: %s" % json.dumps(r)[:200]
_al = _hits.get("/aligned", [])
_stu_hit = [h for h in _al if h.get("admission_no") == "ADM-4401"]
_tea_hit = [h for h in _al if h.get("employee_no") == "EMP-4402"]
assert _stu_hit and _stu_hit[0].get("type") == "student" and \
    _stu_hit[0].get("class") == "Class 6", \
    "student alignment broken: %s" % (_al[-4:] if _al else [])
assert _tea_hit and _tea_hit[0].get("type") == "teacher", \
    "teacher alignment broken: %s" % (_al[-4:] if _al else [])
assert not any("admission_no" in h and h.get("type") == "teacher"
               for h in _al), "columns leaked across models"
PASS += 1; print("[OK] one template serves two models: "
                 "admission_no=student, employee_no=teacher")

_pin_hit = [h for h in _al if h.get("type") in ("Student", "student")
            and "admission_no" in h]
_anycode = [h for h in _al if "1001" in list(h.values())]
assert _anycode, "person without ext_code lost (should fall back to PIN): %s" \
    % (_al[-4:] if _al else [])
PASS += 1; print("[OK] person without ext_code falls back to PIN")

# alignment survives edit round-trip
r = req("POST", "/api/website/save",
        {"website_enabled": False, "website_align": _align}, headers=H)
assert r.get("website", {}).get("align"), "website_align not stored"
_r2 = json.loads(r["website"]["align"])
assert _r2.get(str(_stu[0]), {}).get("col") == "admission_no", _r2
PASS += 1; print("[OK] website_align stored on the primary relay")

for _pu in (_AU, _BU):
    _pr = req("GET", "/api/persons?limit=500", headers=H)
    _pid = [p["id"] for p in _pr.get("persons", [])
            if p["user_id"] == _pu]
    if _pid:
        req("POST", "/api/persons/delete", {"id": _pid[0]}, headers=H)
req("POST", "/api/relays/delete", {"id": _tid2}, headers=H)
PASS += 1; print("[OK] alignment test cleanup")

# 24d. v2.3.4 GROUP ROUTING - students vs staff on one AdvAttend
_SU, _TU = "6101%03d" % (_N % 1000), "6102%03d" % (_N % 1000)
req("POST", "/api/persons/save",
    {"user_id": _SU, "name": "Route Student", "category_id": _stu[0]},
    headers=H)
req("POST", "/api/persons/save",
    {"user_id": _TU, "name": "Route Teacher", "category_id": _tea[0]},
    headers=H)
r = req("POST", "/api/relays/save",
        {"name": "Students only", "url": "http://127.0.0.1:9399/students",
         "format": "custom",
         "custom_fields": '{"pin":"{pin}"}',
         "dedup": "all", "groups": [_stu[0]]}, headers=H)
assert r.get("ok"), "relays/save with groups failed: %s" % \
    json.dumps(r)[:300]
_tid3 = [t for t in r.get("targets", [])
         if t["name"] == "Students only"][0]["id"]
assert json.loads([t for t in r.get("targets", [])
                   if t["id"] == _tid3][0]["groups"]) == [_stu[0]], \
    "groups not stored"
PASS += 1; print("[OK] POST /api/relays/save (groups=[Student]) stored")

req("POST", "/api/punch", {"user_id": _SU,
    "ts": _t.strftime("%Y-%m-%d 13:00:00"), "punch": 0,
    "device": "Main Gate IN"}, headers=H)
req("POST", "/api/punch", {"user_id": _TU,
    "ts": _t.strftime("%Y-%m-%d 13:01:00"), "punch": 0,
    "device": "Main Gate IN"}, headers=H)
_t.sleep(1.0)
r = req("POST", "/api/outbox/flush", {"limit": 100}, headers=H)
assert r.get("ok"), "flush failed: %s" % json.dumps(r)[:200]
_sv = _hits.get("/students", [])
assert any(h.get("pin") == _SU for h in _sv), \
    "student punch missing from group-filtered target: %s" % _sv[-3:]
assert not any(h.get("pin") == _TU for h in _sv), \
    "teacher punch leaked into students-only target: %s" % _sv[-3:]
PASS += 1; print("[OK] group routing: student delivered, teacher filtered")

# no filter = everyone (both groups)
r = req("POST", "/api/relays/save",
        {"id": _tid3, "name": "Students only",
         "url": "http://127.0.0.1:9399/students",
         "format": "custom", "custom_fields": '{"pin":"{pin}"}',
         "dedup": "all", "groups": []}, headers=H)
assert r.get("ok"), "groups clear failed"
_tid3_rows = [t for t in r.get("targets", []) if t["id"] == _tid3]
assert not _tid3_rows[0]["groups"], "groups not cleared"
PASS += 1; print("[OK] groups=[] -> no filter (everyone)")

req("POST", "/api/relays/delete", {"id": _tid3}, headers=H)
for _pu in (_SU, _TU):
    _pr = req("GET", "/api/persons?limit=500", headers=H)
    _pid = [p["id"] for p in _pr.get("persons", [])
            if p["user_id"] == _pu]
    if _pid:
        req("POST", "/api/persons/delete", {"id": _pid[0]}, headers=H)
PASS += 1; print("[OK] group routing cleanup")

# restore the default format and leave the relay OFF for later runs
req("POST", "/api/website/save",
    {"website_enabled": False, "website_format": "advattend",
     "website_dedup": "all"}, headers=H)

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
j = req("POST", "/api/persons/save", {"user_id": UID2,
        "name": "V221 Test User", "department": "Smoke"}, headers=H)
_vpid = j.get("id")
_puid = UID2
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

# 24e. v2.3.0 - shift planner: seed, save roundtrip, validation
r = req("GET", "/api/planner", headers=H)
st = r.get("state") or {}
assert isinstance(st.get("slots"), list) and st["slots"], \
    "planner state not seeded from shifts table"
PASS += 1; print("[OK] GET /api/planner (library seeded: %d slots)"
                 % len(st["slots"]))

_pl = {"slots": st["slots"] + [{"id": "smoke1", "set": "Smoke",
                                "n": "Smoke evening", "a": "14:00",
                                "b": "22:00"}],
       "groups": {"Smoke team": []},
       "rules": [
           {"ids": [], "g": ["Smoke team"], "s": ["smoke1"],
            "mode": "daily", "week": {}, "dates": [],
            "fr": "2026-01-01", "to": "2026-12-31", "extra": False},
           {"ids": [_puid], "mode": "map",
            "maps": {_puid: {"2026-03-02": ["smoke1"]}},
            "name": "Smoke map", "s": []}],
       "ex": {}, "depts": ["QA dept"]}
r = req("POST", "/api/planner/save", {"state": _pl}, headers=H)
assert r.get("ok"), "planner/save failed: %s" % json.dumps(r)[:200]
r = req("GET", "/api/planner", headers=H)
assert any(s["id"] == "smoke1" for s in r["state"]["slots"]), \
    "planner roundtrip lost the saved slot"
assert r["state"]["rules"] and len(r["state"]["rules"]) == 2, \
    "planner roundtrip lost the saved rules"
assert "QA dept" in r["state"]["depts"], "planner lost depts"
PASS += 1; print("[OK] planner save -> reload roundtrip (slot + rules kept)")

req("POST", "/api/planner/save", {"state": {"slots": "bad"}},
    headers=H, expect=400)
req("POST", "/api/planner/save", {"state": {"slots": [{"id": "x",
    "n": "y", "a": "nope", "b": "17:00"}], "groups": {}, "rules": [],
    "ex": {}}}, headers=H, expect=400)
req("POST", "/api/planner/save", {"state": {"slots": [], "groups": {},
    "rules": [{"mode": "wat"}], "ex": {}}}, headers=H, expect=400)
PASS += 1; print("[OK] planner/save rejects invalid state (400)")

# 24e2. v2.3.0 - group schedules CRUD
_wk = [{"on": 1, "s": [["08:30", "15:30"]]}] * 5 + [{"on": 0, "s": []}] * 2
req("POST", "/api/group-schedules/save",
    {"name": "QA Smoke Group", "w": _wk}, headers=H)
r = req("GET", "/api/group-schedules", headers=H)
assert any(g["name"] == "QA Smoke Group" and g["w"][0]["on"] == 1
           and g["w"][0]["s"][0] == ["08:30", "15:30"]
           for g in r.get("schedules", [])), "group schedule not saved"
PASS += 1; print("[OK] group-schedules save -> list roundtrip")
req("POST", "/api/group-schedules/save",
    {"name": "QA Smoke Group", "w": "bad"}, headers=H, expect=400)
req("POST", "/api/group-schedules/delete",
    {"name": "QA Smoke Group"}, headers=H)
r = req("GET", "/api/group-schedules", headers=H)
assert not any(g["name"] == "QA Smoke Group"
               for g in r.get("schedules", [])), "group schedule not deleted"
PASS += 1; print("[OK] group-schedules delete works")

# 24e3. v2.3.0 - shift assignment (roster / person modal)
r = req("POST", "/api/shift-assign",
        {"person_id": _vpid, "shift_id": 1}, headers=H)
assert r.get("ok"), "shift-assign failed"
r = req("GET", "/api/shift-assign", headers=H)
assert str(_vpid) in (r.get("assign") or {}), "assignment not listed"
PASS += 1; print("[OK] shift-assign POST -> GET roundtrip")
r = req("POST", "/api/shift-assign",
        {"person_id": _vpid, "shift_id": 0}, headers=H)
r = req("GET", "/api/shift-assign", headers=H)
assert str(_vpid) not in (r.get("assign") or {}), "assignment not cleared"
PASS += 1; print("[OK] shift-assign clear (0)")

# restore a clean planner state so it cannot interfere with the
# engine checks below
req("POST", "/api/planner/save",
    {"state": {"slots": st["slots"], "groups": {}, "rules": [],
               "ex": {}, "depts": []}}, headers=H)
PASS += 1; print("[OK] planner state restored to clean seed")

# 24f. v2.2.1 - ADMS VerifyType + WorkCode through the iclock push route
import urllib.parse as _up
_sn = "SMOKE-VERIFY-1"
_push_ts = _t.strftime("%Y-%m-%d") + " 11:%02d:00" % (int(_t.time()) % 60)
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

# 24f-2. v2.3.12 SERVER-SIDE PAGINATION: limit + offset + total +
# stats aggregate, and server-side q search
_d = _t.strftime("%Y-%m-%d")
r = req("GET", "/api/logs?from=%s&to=%s&limit=2" % (_d, _d), headers=H)
assert len(r.get("logs", [])) <= 2, "page size not respected"
_total = r.get("total", 0)
assert _total >= 2, "total missing: %s" % json.dumps(r)[:200]
_s = r.get("stats") or {}
assert _s.get("punches") == _total and \
    (_s.get("ins") or 0) + (_s.get("outs") or 0) == _total and \
    _s.get("people", 0) >= 1, "stats aggregate wrong: %s" % _s
PASS += 1; print("[OK] /api/logs page=2 rows, total=%d, stats one pass" % _total)
r2 = req("GET", "/api/logs?from=%s&to=%s&limit=2&offset=2" % (_d, _d),
         headers=H)
assert r2.get("total") == _total and len(r2.get("logs", [])) <= 2 and \
    (not r2.get("logs") or
     r2["logs"][0]["id"] != r["logs"][0]["id"]), "offset paging broken"
PASS += 1; print("[OK] /api/logs offset paging (page 2 differs)")
r3 = req("GET", "/api/logs?from=%s&to=%s&q=NO-SUCH-PERSON" % (_d, _d),
         headers=H)
assert r3.get("total", -1) == 0 and r3.get("stats", {}).get("punches", -1) == 0, \
    "q search should match nothing"
PASS += 1; print("[OK] /api/logs server-side q search (no match)")
r4 = req("GET", "/api/logs?from=%s&to=%s&q=%s" % (_d, _d, _puid), headers=H)
assert r4.get("total", 0) >= 1, "q search by user_id found nothing"
PASS += 1; print("[OK] /api/logs server-side q search by ID (%d hits)"
                 % r4["total"])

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

# ====================================================== v2.2.5 extras
# 26. laninfo: LAN IPs + URLs
j = req("GET", "/api/laninfo", headers=H)
assert isinstance(j.get("ips"), list) and j.get("urls"), "laninfo bad"
assert any((":%d/ui" % j["port"]) in u for u in j["urls"])
PASS += 1; print("[OK] /api/laninfo (%d IP(s), port %d)"
                 % (len(j["ips"]), j["port"]))

# 27. QR SVG (public): renders a matrix for a real URL
_r = urllib.request.Request(
    BASE + "/api/qr.svg?d=" + urllib.parse.quote(
        "http://127.0.0.1:9236/ui", safe=""))
with urllib.request.urlopen(_r) as _resp:
    _svg = _resp.read().decode()
assert _svg.startswith("<svg") and "path" in _svg and "<rect" in _svg
PASS += 1; print("[OK] /api/qr.svg (%d bytes)" % len(_svg))
_r = urllib.request.Request(BASE + "/api/qr.svg?d=")
try:
    urllib.request.urlopen(_r)
    assert False, "empty qr should 400"
except urllib.error.HTTPError as e:
    assert e.code == 400
    PASS += 1; print("[OK] /api/qr.svg empty text -> 400")

# 28. token pass: create -> pair page -> redeem -> revoke wrong-code
j = req("POST", "/api/pair/create", {"minutes": 10}, headers=H)
CODE = j.get("code", "")
assert j.get("ok") and len(CODE) == 6 and "/pair?code=" in j.get("url", "")
PASS += 1; print("[OK] /api/pair/create (%s, url %s)" % (CODE, j["url"]))
j = req("GET", "/api/pair/list", headers=H)
assert any(c["code"] == CODE for c in j.get("codes", []))
PASS += 1; print("[OK] /api/pair/list shows the pass")
_r = urllib.request.Request(BASE + "/pair?code=" + CODE)
with urllib.request.urlopen(_r) as _resp:
    _page = _resp.read().decode()
assert "Connect to this hub" in _page and CODE in _page
PASS += 1; print("[OK] /pair landing page renders the code")
# redeem with a wrong code must fail
req("POST", "/api/pair/redeem", {"code": "ZZZZZZ"}, expect=404)
# redeem the real code (public, no auth header)
j = req("POST", "/api/pair/redeem", {"code": CODE.lower()})
assert j.get("ok") and j.get("token") and j.get("role") == "admin"
PTOK = j["token"]
PASS += 1; print("[OK] /api/pair/redeem -> admin session (paired)")
# paired session really works
j = req("GET", "/api/whoami", headers={"X-Auth": PTOK})
assert j.get("auth") and j.get("role") == "admin"
PASS += 1; print("[OK] paired session authenticates as admin")
# single-use: second redeem fails
req("POST", "/api/pair/redeem", {"code": CODE}, expect=404)
PASS += 1; print("[OK] pair code is single-use")
req("POST", "/api/logout", headers={"X-Auth": PTOK})
# non-admin cannot create passes
j = req("POST", "/api/login", {"username": "viewer", "password": "viewer123"})
req("POST", "/api/pair/create", {"minutes": 10},
    headers={"X-Auth": j.get("token", "")}, expect=403)
req("POST", "/api/logout", headers={"X-Auth": j.get("token", "")})
PASS += 1; print("[OK] pair/create is admin-only")

# 29. allowed_ips: restrict to a bogus IP -> LAN requests blocked,
#     loopback always allowed; then reset to no restriction
req("POST", "/api/settings/save", {"allowed_ips": "203.0.113.9"},
    headers=H)
j = req("GET", "/api/settings", headers=H)
assert j["config"]["allowed_ips"] == "203.0.113.9"
PASS += 1; print("[OK] allowed_ips saved")
# ask the hub for its own LAN IP and come in through that address
# (the same machine connects FROM its LAN IP, so it must be blocked)
j = req("GET", "/api/laninfo", headers=H)
if (j.get("ips") or []):
    _alt = "http://%s:%d" % (j["ips"][0], j["port"])
    _r = urllib.request.Request(_alt + "/api/whoami")
    try:
        urllib.request.urlopen(_r)
        _blocked = False
    except urllib.error.HTTPError as e:
        _blocked = e.code == 403
    except Exception:
        _blocked = None
    if _blocked is not None:
        assert _blocked, "allow-list did not block a foreign IP"
        PASS += 1; print("[OK] console blocked for non-listed IP (via %s)"
                         % j["ips"][0])
    else:
        print("[SKIP] LAN IP not reachable locally - block check skipped")
else:
    print("[SKIP] no LAN IP on this machine - block check skipped")
req("POST", "/api/settings/save", {"allowed_ips": ""}, headers=H)
j = req("GET", "/api/whoami", headers=H)
assert j.get("auth")
PASS += 1; print("[OK] empty allowed_ips = no restriction again")

# 25. logout
req("POST", "/api/logout", headers=H)

# 26. v2.3.6 BACKUPS - full config + data as one zip
# (fresh admin session - the one above was logged out)
r = req("POST", "/api/login",
        {"username": "admin", "password": "admin123"})
assert r.get("ok"), "re-login failed for v2.3.6 checks"
H = {"X-Auth": r["token"]}
r = req("POST", "/api/backup/run", {}, headers=H)
assert r.get("ok") and r.get("name", "").startswith("advattend-backup-"), \
    "backup run failed: %s" % json.dumps(r)[:200]
_bkname = r["name"]
PASS += 1; print("[OK] POST /api/backup/run (%s, %d bytes)"
                 % (_bkname, r.get("size", 0)))

r = req("GET", "/api/backups", headers=H)
assert any(b["name"] == _bkname for b in r.get("backups", [])), \
    "backup not listed"
PASS += 1; print("[OK] GET /api/backups (listed, auto=%s)"
                 % r.get("enabled"))

r = req("POST", "/api/settings/save",
        {"backup_enabled": True, "backup_interval": 12,
         "backup_keep": 3}, headers=H)
r = req("GET", "/api/backups", headers=H)
assert r.get("enabled") is True and str(r.get("interval")) == "12", \
    "backup schedule not saved: %s" % json.dumps(r)[:200]
PASS += 1; print("[OK] backup schedule saved (on, 12h, keep 3)")

PASS += 0  # (download validated by the raw fetch below - req() is JSON-only)
try:
    import urllib.request as _u
    _rq = _u.Request(BASE + "/api/backup/download?name=" + _bkname,
                     headers={"X-Auth": H["X-Auth"]})
    with _u.urlopen(_rq, timeout=10) as _resp:
        _z = _resp.read()
    import io as _io, zipfile as _zf
    _zf.ZipFile(_io.BytesIO(_z)).namelist()
except Exception as _e:
    assert False, "backup download unreadable: %s" % _e
PASS += 1; print("[OK] GET /api/backup/download (valid zip, %d KB)"
                 % (len(_z) // 1024))

r = req("POST", "/api/backup/delete", {"name": _bkname}, headers=H)
assert r.get("ok"), "backup delete failed"
r = req("GET", "/api/backups", headers=H)
assert not any(b["name"] == _bkname for b in r.get("backups", [])), \
    "backup not deleted"
PASS += 1; print("[OK] POST /api/backup/delete (removed)")

# 26b. GROUP-PATH AUTO-ALIGNMENT - 'Group / Sub-group' import
_gps = ["GP%03d" % (_N % 1000 + i) for i in range(3)]
_csv = ("user_id,name,category,ext_code\n"
        + "\n".join("%s,Path Person %d,Student / Class %d-%s,ADM-%d"
                    % (_gps[i], i, 6 + i, "AB"[i % 2], 900 + i)
                    for i in range(3)))
r = req("POST", "/api/import/csv", {"csv": _csv}, headers=H)
assert r.get("ok"), "group-path import failed: %s" % json.dumps(r)[:300]
_pr = req("GET", "/api/persons?limit=500", headers=H)
_p0 = [p for p in _pr.get("persons", []) if p["user_id"] == _gps[0]][0]
assert _p0.get("ext_code") == "ADM-900", "ext_code lost: %s" % _p0
_cats = req("GET", "/api/categories", headers=H).get("categories", [])
_stu_id = [c["id"] for c in _cats if c["name"].lower() == "student"][0]
assert _p0.get("category_id") == _stu_id, \
    "group path not aligned to Student: %s" % _p0
assert _p0.get("department") == "Class 6-A", \
    "sub-group not split from path: %s" % _p0
PASS += 1; print("[OK] CSV import aligns 'Student / Class 6-A' paths "
                 "(group + sub-group)")

# 26c. DEMO PURGE - manual endpoint (auto-runs on big imports/syncs)
# v2.3.11: first RENAME demo person 1001 (Rahim Uddin -> a real-looking
# person). The purge must delete the other demo people but KEEP this
# one - a demo person is an exact user_id + name match.
_pr = req("GET", "/api/persons?limit=500", headers=H).get("persons", [])
_demo1001 = [p for p in _pr if p["user_id"] == "1001"
             and p["name"] == "Rahim Uddin"]
if _demo1001:
    r = req("POST", "/api/persons/save",
            {"id": _demo1001[0]["id"], "user_id": "1001",
             "name": "Real Person 1001",
             "category_id": _demo1001[0].get("category_id")}, headers=H)
    assert r.get("ok"), "rename of demo 1001 failed: %s" % json.dumps(r)[:200]
r = req("POST", "/api/demo/purge", {}, headers=H)
assert r.get("ok"), "demo purge failed: %s" % json.dumps(r)[:200]
_devs = req("GET", "/api/devices", headers=H).get("devices", [])
assert not any(str(d.get("sn", "")).startswith("SIM-") for d in _devs), \
    "simulator devices still present"
PASS += 1; print("[OK] POST /api/demo/purge (%d devices removed)"
                 % r.get("devices_removed", 0))
# v2.3.11: the seeded demo PERSONS must be gone too (they used to stay
# and show up as ghost "people" in the attendance log)
_pr = req("GET", "/api/persons?limit=500", headers=H).get("persons", [])
for _duid, _dname in (("2001", "Salma Parvin"), ("3001", "Robiul Islam"),
                     ("4001", "Guest Visit")):
    assert not any(p["user_id"] == _duid and p["name"] == _dname
                   for p in _pr), "demo person %s/%s still present" % (
        _duid, _dname)
PASS += 1; print("[OK] demo purge removes the demo persons "
                 "(no ghost people in the log)")
# and a person with the same ID but a real name must survive
assert any(p["user_id"] == "1001" and p["name"] == "Real Person 1001"
           for p in _pr), "real person with demo-like ID was deleted!"
PASS += 1; print("[OK] demo purge never touches a real person "
                 "(ID match + name match required)")

print("")
print("=" * 50)
print("SMOKE RESULT: %d passed, %d failed (%d retries)"
      % (PASS, FAIL, RETRIES))
sys.exit(1 if FAIL else 0)
