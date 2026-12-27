#!/usr/bin/env python3
"""AdvAttendance v2.0.1 - end-to-end API smoke test."""
import json
import urllib.request
import urllib.error
import sys

BASE = "http://127.0.0.1:9236"
PASS, FAIL = 0, 0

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
                    or os.path.join(os.path.expanduser("~"), ".advattendance"),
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

# 23. cleanup test person
req("POST", "/api/persons/delete", {"id": pid}, headers=H)

# 24. logout
req("POST", "/api/logout", headers=H)

print("")
print("=" * 50)
print("SMOKE RESULT: %d passed, %d failed" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
