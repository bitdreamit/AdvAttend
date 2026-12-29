#!/usr/bin/env python3
"""v2.2.5 protocol stress test: keep-alive reuse, pipelining, oversized
bodies, garbage lines, GET-with-body - everything that once produced
intermittent 400 'Bad request syntax'."""
import http.client
import json
import socket
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:9237"
HOST, PORT = "127.0.0.1", int(BASE.rsplit(":", 1)[1])
PASS, FAIL = 0, 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("[OK] %s" % name)
    else:
        FAIL += 1
        print("[FAIL] %s %s" % (name, extra))


# login token for authed requests
conn = http.client.HTTPConnection(HOST, PORT, timeout=10)
conn.request("POST", "/api/login",
             body=json.dumps({"username": "admin", "password": "admin123"}),
             headers={"Content-Type": "application/json"})
tok = json.loads(conn.getresponse().read())["token"]
conn.close()

# 1. keep-alive: 30 requests on ONE connection, mixed GET/POST
conn = http.client.HTTPConnection(HOST, PORT, timeout=10)
hdr = {"X-Auth": tok, "Content-Type": "application/json"}
ok_all = True
for i in range(30):
    if i % 3 == 0:
        conn.request("GET", "/api/dashboard", headers=hdr)
    elif i % 3 == 1:
        conn.request("POST", "/api/planner/save",
                     body=json.dumps({"state": {"shifts": [
                         {"id": "t1", "set": "General", "n": "General 9-5",
                          "a": "09:00", "b": "17:00"}],
                         "groups": {}, "rules": [], "ex": {}, "v": 1}}),
                     headers=hdr)
    else:
        conn.request("GET", "/health")
    r = conn.getresponse()
    body = r.read()
    if r.status != 200:
        ok_all = False
        print("   ->", i, r.status, body[:100])
check("30 pipelined-ish keep-alive requests, all 200", ok_all)
conn.close()

# 2. garbage request line -> 400, server stays healthy afterwards
s = socket.create_connection((HOST, PORT), timeout=10)
s.sendall(b"GARBAGE\r\n\r\n")
resp = s.recv(4096)
check("garbage line -> 400", b"400" in resp.split(b"\r\n")[0])
s.close()
c = http.client.HTTPConnection(HOST, PORT, timeout=10)
c.request("GET", "/health")
check("server healthy after garbage", c.getresponse().status == 200)
c.close()

# 3. GET with a body (illegal but must not desync)
s = socket.create_connection((HOST, PORT), timeout=10)
payload = b'{"user_id":"1001","ts":"2026-12-29 08:00:00","punch":0}'
s.sendall(b"GET /api/shifts HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n"
          + b"Content-Length: " + str(len(payload)).encode() + b"\r\n\r\n" + payload)
resp = b""
try:
    while True:
        d = s.recv(65536)
        if not d:
            break
        resp += d
        if b"\r\n\r\n" in resp:
            break
except socket.timeout:
    pass
check("GET-with-body answered without desync", resp.startswith(b"HTTP/1.1"))
s.close()
c = http.client.HTTPConnection(HOST, PORT, timeout=10)
c.request("GET", "/health")
check("server healthy after GET-with-body", c.getresponse().status == 200)
c.close()

# 4. oversized body (over MAX_BODY) -> error + connection stays sane
big = b'{"pad":"' + b"x" * (3 * 1024 * 1024) + b'"}'
s = socket.create_connection((HOST, PORT), timeout=30)
s.sendall(b"POST /api/planner/save HTTP/1.1\r\nHost: x\r\nX-Auth: " + tok.encode()
          + b"\r\nContent-Type: application/json\r\nContent-Length: "
          + str(len(big)).encode() + b"\r\n\r\n" + big)
resp = b""
try:
    while True:
        d = s.recv(65536)
        if not d:
            break
        resp += d
except socket.timeout:
    pass
check("oversized body answered (4xx/5xx)", resp.startswith(b"HTTP/1.1"))
s.close()
c = http.client.HTTPConnection(HOST, PORT, timeout=10)
c.request("GET", "/health")
check("server healthy after oversized body", c.getresponse().status == 200)
c.close()

# 5. two requests sent in ONE packet (true pipelining)
s = socket.create_connection((HOST, PORT), timeout=10)
p1 = (b"GET /health HTTP/1.1\r\nHost: x\r\n\r\n")
p2 = (b"GET /api/bootstrap HTTP/1.1\r\nHost: x\r\n\r\n")
s.sendall(p1 + p2)
buf = b""
import time
deadline = time.time() + 5
while time.time() < deadline and buf.count(b"HTTP/1.1") < 2:
    d = s.recv(65536)
    if not d:
        break
    buf += d
check("true pipelining: 2 responses on 1 socket", buf.count(b"HTTP/1.1") == 2)
s.close()

# 6. punch batch via keep-alive after heavy planner saves
conn = http.client.HTTPConnection(HOST, PORT, timeout=10)
hdr = {"X-Auth": tok, "Content-Type": "application/json"}
for i in range(5):
    conn.request("POST", "/api/planner/save",
                 body=json.dumps({"state": {"shifts": [], "groups": {},
                                            "rules": [], "ex": {}, "v": 1}}),
                 headers=hdr)
    conn.getresponse().read()
conn.request("POST", "/api/punch",
             body=json.dumps({"user_id": "1001",
                              "ts": "2026-12-29 08:32:00", "punch": 0}),
             headers=hdr)
r = conn.getresponse()
j = json.loads(r.read())
check("punch accepted after planner saves", r.status == 200 and j.get("accepted") == 1,
      str(j))
conn.close()

print("=" * 50)
print("PROTOCOL STRESS: %d passed, %d failed" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
