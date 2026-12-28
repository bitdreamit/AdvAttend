#!/usr/bin/env python3
"""Capture fresh v2.2.0 console screenshots -> /tmp/shots/*.jpg
Run from repo root. Boots an isolated hub, seeds demo data, shoots."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB = os.path.join(ROOT, "tool", "windows", "hub", "advattend.py")
OUT = "/tmp/shots"
os.makedirs(OUT, exist_ok=True)

data = tempfile.mkdtemp(prefix="advatt-shots-")
env = dict(os.environ, ADVATT_DATA=data, HOME=data, USERPROFILE=data,
           APPDATA=data)
hub = subprocess.Popen([sys.executable, HUB, "serve"],
                       cwd=os.path.dirname(HUB), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def api(path, body=None, tok=None):
    if tok is None:
        for _ in range(60):
            try:
                urllib.request.urlopen("http://127.0.0.1:9236/health",
                                       timeout=2).read()
                break
            except Exception:
                time.sleep(0.5)
        tok = json.loads(urllib.request.urlopen(urllib.request.Request(
            "http://127.0.0.1:9236/api/login",
            data=json.dumps({"username": "admin",
                             "password": "admin123"}).encode(),
            headers={"Content-Type": "application/json"}),
            timeout=5).read())["token"]
    req = urllib.request.Request(
        "http://127.0.0.1:9236/api" + path,
        data=json.dumps(body).encode() if body is not None else None,
        method="POST" if body is not None else "GET",
        headers={"Content-Type": "application/json", "X-Auth": tok})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


try:
    # let simulators generate a realistic punch history
    print("warming up simulators (10s)...")
    time.sleep(10)
    tok = json.loads(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:9236/api/login",
        data=json.dumps({"username": "admin",
                         "password": "admin123"}).encode(),
        headers={"Content-Type": "application/json"}),
        timeout=5).read())["token"]
    persons = api("/persons", tok=tok)["persons"]
    print("seeded persons:", len(persons))
    # seed one pending leave + comp-off + a visitor inside
    api("/leaves/save", {"person_id": persons[0]["id"], "type": "Annual",
        "date_from": time.strftime("%Y-%m-%d"),
        "date_to": time.strftime("%Y-%m-%d"), "days": 1,
        "reason": "family event"}, tok)
    api("/leaves/save", {"person_id": persons[1]["id"], "type": "Comp-off",
        "date_from": time.strftime("%Y-%m-%d"),
        "date_to": time.strftime("%Y-%m-%d"), "days": 1,
        "reason": "weekend deployment"}, tok)
    api("/visitors/save", {"name": "Guest Visit", "org": "ACME Ltd",
        "host": "Admin", "purpose": "vendor meeting", "pass_no": "V-101",
        "phone": "017xx-xxxxxx"}, tok)
    api("/corrections/save", {"user_id": persons[2]["user_id"],
        "ts": time.strftime("%Y-%m-%d") + " 09:12:00", "punch": 0,
        "reason": "device missed the punch"}, tok)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 860})
        pg.goto("http://127.0.0.1:9236/ui", wait_until="domcontentloaded")
        time.sleep(3)
        pg.screenshot(path=OUT + "/start.jpg", type="jpeg", quality=72)
        pg.screenshot(path=OUT + "/login.jpg", type="jpeg", quality=72)
        # sign in
        pg.fill("#lgUser", "admin")
        pg.fill("#lgPass", "admin123")
        pg.click("#lgGo")
        time.sleep(2.5)

        def shoot(tab, name, wait=1.2):
            pg.evaluate(
                "document.querySelectorAll('details.fg')"
                ".forEach(function(d){d.open=true});")
            time.sleep(0.2)
            pg.click('[data-tab="%s"]' % tab)
            time.sleep(wait)
            pg.screenshot(path=OUT + "/%s.jpg" % name, type="jpeg", quality=72)
            print("shot:", name)

        shoot("dashboard", "dashboard", 2.0)
        shoot("devices", "devices")
        shoot("users", "users", 1.6)
        shoot("attendance", "attendance", 1.6)
        shoot("shifts", "shifts", 1.6)
        shoot("f3", "leaves", 1.8)
        shoot("f8", "visitors", 1.6)
        shoot("f5", "rules", 1.6)
        shoot("sync", "sync", 1.6)
        shoot("settings", "settings", 1.6)
        b.close()
    print("DONE ->", OUT)
finally:
    hub.terminate()
    try:
        hub.wait(timeout=10)
    except Exception:
        hub.kill()
