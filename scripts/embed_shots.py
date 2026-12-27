#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AdvAttendance v1.0.0 - embed screenshots into console.html's Guide tab.

Takes scripts/shots/*.png, converts to compact JPEG, base64-encodes and
injects them between the /*SHOTS*/ markers in tool/console.html.

Keys used by the guide (buildGuide() in console.html):
  start, login, dashboard, devices, users, logs, reports, shifts,
  sync, settings, build

Windows-specific shots (start, build) are rendered terminal mockups
generated here with PIL - the sandbox cannot run Windows.
"""
import base64
import io
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("[X] Pillow required to embed shots: pip install pillow")
    sys.exit(1)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "scripts", "shots")
CONSOLE = os.path.join(ROOT, "tool", "console.html")

KEYS = ["start", "login", "dashboard", "devices", "users", "logs",
        "reports", "shifts", "sync", "settings", "build"]

WIDTH = 1100
QUALITY = 58


def img_to_b64(path):
    im = Image.open(path).convert("RGB")
    if im.width > WIDTH:
        h = int(im.height * WIDTH / im.width)
        im = im.resize((WIDTH, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=QUALITY, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), len(buf.getvalue())


def font(sz, mono=True):
    for p in (["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"] if mono else
              ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def terminal_mockup(lines, title, outfile):
    """Render a Windows-console-style window (for start / build shots)."""
    W, PAD = 1000, 28
    f = font(17)
    ftitle = font(14)
    lh = 26
    H = PAD * 2 + 40 + lh * len(lines)
    im = Image.new("RGB", (W, H), (12, 12, 12))
    d = ImageDraw.Draw(im)
    # title bar
    d.rectangle([0, 0, W, 34], fill=(28, 28, 28))
    d.text((14, 9), title, fill=(220, 220, 220), font=ftitle)
    for i, c in enumerate((232, 17, 17)):
        d.ellipse([W - 108 + i * 32, 12, W - 96 + i * 32, 24], fill=c)
    y = 40 + PAD
    for ln, color in lines:
        d.text((PAD, y), ln, fill=color, font=f)
        y += lh
    im.save(outfile, "PNG")
    return outfile


def make_start_mockup():
    lines = [
        ("AdvAttendance hub 1.0.0 - starting...", (240, 240, 240)),
        ("Console : http://127.0.0.1:9236/ui", (148, 170, 255)),
        ("Login   : admin / admin123", (148, 170, 255)),
        ("", (240, 240, 240)),
        ("AdvAttendance v1.0.0 hub", (240, 240, 240)),
        ("  Console : http://127.0.0.1:9236/ui", (240, 240, 240)),
        ("  Health  : http://127.0.0.1:9236/health", (240, 240, 240)),
        ("  Data    : C:\\Users\\you\\.advattendance", (240, 240, 240)),
        ("  Login   : admin / admin123  (operator, viewer)", (240, 240, 240)),
        ("  Stop    : Ctrl+C", (240, 240, 240)),
        ("[2026-12-27 08:00:02] [hub] hub serving on port 9236", (120, 200, 120)),
        ("[2026-12-27 08:00:03] [device] device poller started", (120, 200, 120)),
        ("[2026-12-27 08:00:03] [seed] demo data seeded: 12 persons", (120, 200, 120)),
    ]
    return terminal_mockup(lines, "AdvAttendance hub 1.0.0  -  run_hub.bat",
                           os.path.join(SHOTS, "start.png"))


def make_build_mockup():
    lines = [
        ("C:\\AdvAttendance> build.cmd", (240, 240, 240)),
        ("[i] Using python", (240, 240, 240)),
        ("AdvAttendance v1.0.0 - build-all", (240, 240, 240)),
        ("------------------------------------------------------------", (110, 110, 110)),
        ("  1/6  verify the complete file list", (240, 240, 240)),
        ("[OK] all 16 required files present", (120, 200, 120)),
        ("  2/6  byte-compile every .py (syntax gate)", (240, 240, 240)),
        ("[OK] tool/, scripts/ compile clean", (120, 200, 120)),
        ("  3/6  sanity-parse console.html (THE ONE UI)", (240, 240, 240)),
        ("[OK] console.html complete (95 KB)", (120, 200, 120)),
        ("  4/6  hub self-check (doctor, offline checks)", (240, 240, 240)),
        ("[OK] doctor: 11 checks green", (120, 200, 120)),
        ("  5/6  stage + package", (240, 240, 240)),
        ("  6/6  SHA256 checksums", (240, 240, 240)),
        ("============================================================", (110, 110, 110)),
        ("  BUILD OK - artifacts in dist/:", (120, 200, 120)),
        ("    AdvAttendance-v1.0.0-portable.zip     138.4 KB", (240, 240, 240)),
        ("    AdvAttendance-v1.0.0-source.zip       146.1 KB", (240, 240, 240)),
        ("    SHA256SUMS-1.0.0.txt", (240, 240, 240)),
    ]
    return terminal_mockup(lines, "build.cmd  -  AdvAttendance one-click build",
                           os.path.join(SHOTS, "build.png"))


def main():
    make_start_mockup()
    make_build_mockup()
    shots = {}
    total = 0
    for key in KEYS:
        p = os.path.join(SHOTS, key + ".png")
        if not os.path.exists(p):
            print("[!] missing shot: %s (skipped)" % key)
            continue
        b64, size = img_to_b64(p)
        shots[key] = b64
        total += size
        print("[OK] %-10s %6.1f KB" % (key, size / 1024))
    import json
    js = json.dumps(shots, separators=(",", ":"))
    html = open(CONSOLE, encoding="utf-8").read()
    open_marker_s = "/*SHOTS*/"
    first = html.find(open_marker_s)
    if first < 0:
        print("[X] /*SHOTS*/ marker not found in console.html")
        sys.exit(1)
    second = html.find(open_marker_s, first + len(open_marker_s))
    new_html = (html[:first + len(open_marker_s)] + js +
                html[second:])
    open(CONSOLE, "w", encoding="utf-8").write(new_html)
    print("")
    print("[OK] embedded %d shots (%.1f KB total) -> console.html (%.1f KB)"
          % (len(shots), total / 1024, len(new_html) / 1024))


if __name__ == "__main__":
    main()
