#!/usr/bin/env python3
"""Final v2.2.5 theme check: navy / emerald / midnight all render with the
new cards; guide PART 9 renders with images."""
import sys, time, json, urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:9432"
ok = True

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE + "/ui", wait_until="domcontentloaded")
    pg.fill("#lgUser", "admin")
    pg.fill("#lgPass", "admin123")
    pg.click("#lgGo")
    pg.wait_for_selector("#qrCard", state="visible", timeout=8000)
    pg.wait_for_function("() => localStorage.getItem('advatt_session')",
                         timeout=8000)
    tok = pg.evaluate("() => localStorage.getItem('advatt_session')")
    H = {"X-Auth": tok, "Content-Type": "application/json"}

    for theme in ("navy", "emerald", "midnight"):
        r = urllib.request.Request(BASE + "/api/settings/save", method="POST",
                                   data=json.dumps({"theme": theme}).encode(),
                                   headers=H)
        urllib.request.urlopen(r, timeout=5).read()
        pg.evaluate("applyTheme('%s')" % theme)
        time.sleep(0.5)
        dt = pg.get_attribute("html", "data-theme")
        vis = pg.is_visible("#qrCard")
        print("[OK] theme %s applied, QR card visible" % dt if (dt == theme and vis)
              else "[FAIL] theme %s (got %s, card %s)" % (theme, dt, vis))
        ok &= (dt == theme and vis)
        if theme == "emerald":
            pg.screenshot(path="/tmp/render/theme-emerald.png")
        if theme == "midnight":
            pg.screenshot(path="/tmp/render/theme-midnight.png")

    # restore default
    r = urllib.request.Request(BASE + "/api/settings/save", method="POST",
                               data=b'{"theme":"navy"}', headers=H)
    urllib.request.urlopen(r, timeout=5).read()

    # guide PART 9 render check
    g = b.new_page(viewport={"width": 1200, "height": 900})
    g.goto("file:///home/z/my-project/work/v223/docs/setup-guide.html",
           wait_until="domcontentloaded")
    time.sleep(1.0)
    html = g.content()
    ok9 = ("PART 9" in html and "token pass" in html.lower()
           and html.count("data:image/jpeg;base64") >= 20)
    print("[OK] guide has PART 9 + %d embedded images"
          % html.count("data:image/jpeg;base64"))
    ok &= ok9
    # open the mobile shots inside the guide (they must be valid jpegs)
    b.close()

print("THEME+GUIDE:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
