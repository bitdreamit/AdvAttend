#!/usr/bin/env python3
"""AdvAttendance v2.0.2 - embed the console into the hub (AdvPrint pattern).

Reads tool/windows/hub/console.html and injects it into BOTH hub copies
as the CONSOLE_HTML_B64 mega-string (base64 - no escaping hazards),
between the EMBEDDED CONSOLE markers. Idempotent: re-running replaces
the previous embed. The hub serves the embedded copy first and falls
back to the disk file, so dev edits work by re-running this script.
"""
import base64
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = "# === EMBEDDED CONSOLE START (scripts/embed_console.py) ==="
END = "# === EMBEDDED CONSOLE END ==="


def embed(hub_path, console_path):
    html = open(console_path, encoding="utf-8").read()
    b64 = base64.b64encode(html.encode("utf-8")).decode("ascii")
    lines = [b64[i:i + 120] for i in range(0, len(b64), 120)]
    block = [START, "CONSOLE_HTML_B64 = (  # console.html, base64 utf-8"]
    for i, ln in enumerate(lines):
        block.append('    "%s"%s' % (ln, "" if i == len(lines) - 1 else ""))
    block[-1] = '    "%s")' % lines[-1]
    block.append(END)

    src = open(hub_path, encoding="utf-8", newline="").read()
    s = src.find(START)
    if s >= 0:
        e = src.find(END, s)
        assert e > s, "marker mismatch in %s" % hub_path
        src = src[:s] + "\n".join(block) + src[e + len(END):]
    else:
        if not src.endswith("\n"):
            src += "\n"
        src += "\n".join(block) + "\n"
    open(hub_path, "w", encoding="utf-8", newline="").write(src)
    print("[OK] embedded %d KB of console into %s"
          % (len(html) // 1024, os.path.relpath(hub_path, ROOT)))


def main():
    console = os.path.join(ROOT, "tool", "windows", "hub", "console.html")
    if not os.path.isfile(console):
        sys.exit("console.html not found at " + console)
    for hub in ("tool/windows/hub/advattendance.py",
                "tool/unix/hub/advattendance.py"):
        p = os.path.join(ROOT, hub)
        embed(p, console)
    # keep the two hub copies byte-identical (AdvPrint invariant)
    win = open(os.path.join(ROOT, "tool/windows/hub/advattendance.py"),
               "rb").read()
    unix = os.path.join(ROOT, "tool/unix/hub/advattendance.py")
    open(unix, "wb").write(win)
    print("[OK] unix hub copy synced byte-identical to windows hub")


if __name__ == "__main__":
    main()
