#!/usr/bin/env python3
"""Capture fresh v2.2.5 screenshots (desktop + mobile + pair page)
directly into docs/shots/ - run from the tree root.
Boots an isolated hub on port 9433, shoots, terminates it."""
import json, os, subprocess, sys, tempfile, time, urllib.request

ROOT = "/home/z/my-project/work/v223"
HUB = os.path.join(ROOT, "tool", "windows", "hub", "advattend.py")
OUT = os.path.join(ROOT, "docs", "shots")
PORT = 9433
os.makedirs(OUT, exist_ok=True)
data = tempfile.mkdtemp(prefix="advatt-shots225-")
env = dict(os.environ, ADVATT_DATA=data, HOME=data, USERPROFILE=data,
           APPDATA=data, ADVATT_PORT=str(PORT))
hub = subprocess.Popen([sys.executable, HUB, "serve", str(PORT)],
                       cwd=os.path.dirname(HUB), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
B = "http://127.0.0.1:%d" % PORT


def wait_hub():
    for _ in range(60):
        try:
            urllib.request.urlopen(B + "/health", timeout=2).read()
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("hub did not start")


def api(path, body=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok:
        h["X-Auth"] = tok
    r = urllib.request.Request(B + "/api" + path,
                               data=json.dumps(body).encode()
                               if body is not None else None,
                               method="POST" if body is not None else "GET",
                               headers=h)
    return json.loads(urllib.request.urlopen(r, timeout=5).read())


try:
    wait_hub()
    print("warming up simulators (10s)...")
    time.sleep(10)
    tok = api("/login", {"username": "admin", "password": "admin123"})["token"]
    persons = api("/persons", tok=tok)["persons"]
    print("seeded persons:", len(persons))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()

        # ---------- desktop ----------
        pg = b.new_page(viewport={"width": 1440, "height": 860})
        pg.goto(B + "/ui", wait_until="domcontentloaded")
        time.sleep(2.5)
        pg.screenshot(path=OUT + "/01-login.jpg", type="jpeg", quality=75)
        pg.fill("#lgUser", "admin")
        pg.fill("#lgPass", "admin123")
        pg.click("#lgGo")
        time.sleep(2.5)
        pg.screenshot(path=OUT + "/02-dashboard.jpg", type="jpeg", quality=75)
        print("shot: 01-login, 02-dashboard (with QR connect card)")

        # settings (now carries the Access-from-network card)
        pg.click('[data-tab="settings"]')
        time.sleep(1.6)
        pg.screenshot(path=OUT + "/16-settings.jpg", type="jpeg", quality=75)
        print("shot: 16-settings (with access-from-network card)")

        # create a real pair pass, re-open dashboard so the QR shows it
        pj = api("/pair/create", {"minutes": 10}, tok=tok)
        code = pj["code"]
        pg.click('[data-tab="dashboard"]')
        time.sleep(1.2)
        pg.evaluate(
            "fetch('/api/pair/list',{headers:{'X-Auth':'" + tok +
            "'}}).then(function(){})")
        time.sleep(0.4)

        # ---------- mobile ----------
        mob = b.new_page(viewport={"width": 390, "height": 844},
                         user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0"
                         " like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148")
        # mobile: open the pair page (what the phone shows after scanning)
        mob.goto(B + "/pair?code=" + code, wait_until="domcontentloaded")
        time.sleep(1.0)
        mob.screenshot(path=OUT + "/20-pair-mobile.jpg", type="jpeg",
                       quality=78)
        print("shot: 20-pair-mobile (token pass page)")
        # complete the pairing -> console on the phone
        mob.click("#go")
        mob.wait_for_url("**/ui**", timeout=8000)
        time.sleep(2.5)
        mob.screenshot(path=OUT + "/19-mobile-dash.jpg", type="jpeg",
                       quality=78)
        print("shot: 19-mobile-dash (paired phone on the dashboard)")

        b.close()
finally:
    hub.terminate()
    try:
        hub.wait(timeout=10)
    except Exception:
        hub.kill()
print("DONE ->", OUT)
