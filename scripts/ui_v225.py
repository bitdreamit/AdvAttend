#!/usr/bin/env python3
"""AdvAttend v2.2.5 - UI verification with Playwright:
desktop + mobile viewports, JS error count, QR card, token pass
end-to-end (create pass in console UI -> open /pair on mobile ->
paired session lands on the console), table scroll-wrap check."""
import json, sys, time, urllib.request, urllib.parse
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:9432"
PASS, FAIL = [], []

def chk(name, ok, extra=""):
    (PASS if ok else FAIL).append(name + (" " + extra if extra else ""))
    print(("[OK] " if ok else "[FAIL] ") + name, extra)

with sync_playwright() as p:
    b = p.chromium.launch()

    # ============ DESKTOP ============
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text)
          if m.type == "error" else None)
    pg.goto(BASE + "/ui", wait_until="domcontentloaded")
    pg.fill("#lgUser", "admin")
    pg.fill("#lgPass", "admin123")
    pg.click("#lgGo")
    pg.wait_for_selector("#qrCard", state="visible", timeout=8000)
    time.sleep(1.2)

    # QR rendered?
    src = pg.get_attribute("#qrImg", "src")
    chk("desktop: QR img has /api/qr.svg src", "/api/qr.svg?d=" in (src or ""))
    nat = pg.evaluate("() => { var i = document.getElementById('qrImg');"
                      " return i.complete && i.naturalWidth > 0; }")
    chk("desktop: QR image actually rendered", bool(nat),
        "naturalWidth ok" if nat else "")
    urlsel = pg.inner_text("#qrNet")
    chk("desktop: laninfo chip", "network IP" in urlsel, urlsel)

    # IP select populated + URL shape
    opt = pg.evaluate("() => document.getElementById('qrIp').value")
    chk("desktop: hub URL in select", "/ui" in opt, opt)

    # token pass flow in the console UI
    pg.click("#qrPass")
    pg.wait_for_selector("#qrBigCode", state="visible")
    pg.wait_for_function(
        "() => document.getElementById('qrBigCode').textContent.length === 6")
    code = pg.inner_text("#qrBigCode").strip()
    chk("desktop: pair pass created in UI", len(code) == 6, code)
    src2 = pg.get_attribute("#qrImg", "src")
    chk("desktop: QR switched to pair URL",
        "code=" + code in urllib.parse.unquote(src2 or ""),
        "src=%s" % (src2 or "")[:80])
    left = pg.inner_text("#qrLeft")
    chk("desktop: countdown ticking", "expires in 09:" in left or
        "expires in 10:" in left, left)
    cap = pg.inner_text("#qrCap")
    chk("desktop: caption mentions paired scan", "paired" in cap, cap[:40])

    # settings: access card
    pg.click('[data-tab="settings"]')
    pg.wait_for_selector("#setAllowedIps", state="visible")
    time.sleep(0.8)
    lan = pg.inner_text("#lanIps")
    chk("settings: LAN IPs shown", "network IPs" in lan, lan[:60])
    chk("settings: firewall cmd present",
        pg.evaluate("() => _fwCmd.includes('netsh advfirewall')"))
    pg.fill("#setAllowedIps", "192.168.1.20")
    pg.click("#settingsSave")
    time.sleep(0.8)
    # needs auth - fetch via session token from localStorage
    tok = pg.evaluate("() => localStorage.getItem('advatt_session')")
    r = urllib.request.Request(BASE + "/api/settings",
                               headers={"X-Auth": tok})
    j = json.load(urllib.request.urlopen(r))
    chk("settings: allowed_ips saved",
        j["config"]["allowed_ips"] == "192.168.1.20",
        j["config"]["allowed_ips"])
    pg.fill("#setAllowedIps", "")
    pg.click("#settingsSave")
    time.sleep(0.6)

    # tables wrapped
    wrapped = pg.evaluate(
        "() => { var t = document.querySelectorAll('table');"
        " var w = 0; t.forEach(function(x){"
        " if (x.parentElement.classList.contains('tblwrap')) w++; });"
        " return [w, t.length]; }")
    chk("desktop: tables scroll-wrapped",
        wrapped[0] == wrapped[1] and wrapped[1] > 5, str(wrapped))
    derrors = [e for e in errors if "favicon" not in e]
    chk("desktop: 0 JS errors", len(derrors) == 0,
        ("; ".join(derrors[:3]))[:120])

    # ============ MOBILE (paired phone) ============
    # fresh pass for the phone (create directly via API)
    r = urllib.request.Request(BASE + "/api/pair/create", method="POST",
                               data=b'{"minutes": 10}',
                               headers={"X-Auth": tok,
                                        "Content-Type": "application/json"})
    pj = json.load(urllib.request.urlopen(r))
    pair_url = pj["url"].replace("21.0.3.204", "127.0.0.1")
    chk("mobile: pair URL available", "code=" in pair_url, pair_url[:60])

    mob = b.new_page(viewport={"width": 390, "height": 844},
                     user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0"
                                 " like Mac OS X) AppleWebKit/605.1.15"))
    merrors = []
    mob.on("pageerror", lambda e: merrors.append(str(e)))
    mob.goto(pair_url, wait_until="domcontentloaded")
    chk("mobile: /pair page shows hub", "Hub" in mob.inner_text("h1"))
    chk("mobile: /pair shows the code", pj["code"] in
        mob.inner_text(".code"))
    mob.click("#go")
    mob.wait_for_url("**/ui**", timeout=8000)
    mob.wait_for_selector("#qrCard", state="visible", timeout=8000)
    time.sleep(1.0)
    role = mob.evaluate("() => localStorage.getItem('advatt_role')")
    chk("mobile: paired -> console open, admin role", role == "admin", role)
    chk("mobile: dashboard QR card visible",
        mob.is_visible("#qrCard"))

    # mobile tables: wrapped + scrollable inside the card, page not broken
    mstat = mob.evaluate(
        "() => { var out = {wrap: 0, total: 0, scroll: 0, pageOver: 0};"
        " document.querySelectorAll('table').forEach(function(t){"
        " out.total++;"
        " if (t.parentElement.classList.contains('tblwrap')) out.wrap++;"
        " var p = t.parentElement;"
        " if (p.scrollWidth > p.clientWidth + 2) out.scroll++; });"
        " out.pageOver = document.documentElement.scrollWidth -"
        " document.documentElement.clientWidth;"
        " return out; }")
    chk("mobile: tables wrapped", mstat["wrap"] == mstat["total"],
        str(mstat))
    chk("mobile: page has no horizontal overflow",
        mstat["pageOver"] <= 0, "overflow=%d px" % mstat["pageOver"])

    # a wide table really scrolls inside its card on the phone
    wide = mob.evaluate(
        "() => { var c = document.createElement('div');"
        " c.innerHTML = '<table class=\"tbl\"><tr>' +"
        " Array(14).join('<td>loooong column value</td>') + '</tr></table>';"
        " document.querySelector('#qrCard .cb').appendChild(c.firstChild);"
        " var t = c.querySelector ? null : null; return 0; }")
    wide = mob.evaluate(
        "() => { var t = document.querySelector('#qrCard table');"
        " if (!t) return -1;"
        " var w = t.parentElement;"
        " return (w.classList.contains('tblwrap') &&"
        " w.scrollWidth > w.clientWidth) ? 1 : 0; }")
    chk("mobile: wide table scrolls inside its card", wide == 1,
        "scrolls=%s" % wide)
    mob.evaluate(
        "() => { var t = document.querySelector('#qrCard table');"
        " if (t) t.parentElement.remove(); }")
    # mobile QR card visible in the viewport flow
    box = mob.locator("#qrCard").bounding_box()
    chk("mobile: QR card inside viewport width",
        box and box["width"] <= 390, str(box["width"] if box else None))
    merrors = [e for e in merrors if "favicon" not in e]
    chk("mobile: 0 JS errors", len(merrors) == 0,
        ("; ".join(merrors[:3]))[:120])

    b.close()

print("")
print("=" * 50)
print("UI RESULT: %d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
