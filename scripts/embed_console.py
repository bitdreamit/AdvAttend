#!/usr/bin/env python3
"""AdvAttend v2.0.2 - embed the console into the hub (AdvPrint pattern).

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
    import time as _t
    html = open(console_path, encoding="utf-8").read()
    html = html.replace("__BUILD_STAMP__",
                         _t.strftime("%Y-%m-%d %H:%M"))
    b64 = base64.b64encode(html.encode("utf-8")).decode("ascii")
    lines = [b64[i:i + 120] for i in range(0, len(b64), 120)]
    block = [START, "CONSOLE_HTML_B64 = (  # console.html, base64 utf-8"]
    for ln in lines:
        block.append('    "%s"' % ln)
    block[-1] = '    "%s")' % lines[-1]
    block.append(END)

    src = open(hub_path, encoding="utf-8", newline="").read()
    s = src.find(START)
    if s >= 0:
        # remove the previous embed wherever it sits, then re-insert
        # in the correct place (before the __main__ guard)
        e = src.find(END, s)
        assert e > s, "marker mismatch in %s" % hub_path
        src = src[:s] + src[e + len(END):]
    # MUST sit BEFORE the __main__ guard: when the hub runs as a
    # script, main() blocks in serve_forever and code after the
    # guard would never execute (the embed would stay undefined).
    g = src.find('if __name__ == "__main__"')
    assert g > 0, "main guard not found in %s" % hub_path
    src = src[:g].rstrip("\n") + "\n\n\n" + "\n".join(block) + "\n\n\n" + src[g:]
    open(hub_path, "w", encoding="utf-8", newline="").write(src)
    print("[OK] embedded %d KB of console into %s"
          % (len(html) // 1024, os.path.relpath(hub_path, ROOT)))


def main():
    console = os.path.join(ROOT, "tool", "windows", "hub", "console.html")
    if not os.path.isfile(console):
        sys.exit("console.html not found at " + console)
    for hub in ("tool/windows/hub/advattend.py",
                "tool/unix/hub/advattend.py"):
        p = os.path.join(ROOT, hub)
        embed(p, console)
    # keep the two hub copies byte-identical (AdvPrint invariant)
    win = open(os.path.join(ROOT, "tool/windows/hub/advattend.py"),
               "rb").read()
    unix = os.path.join(ROOT, "tool/unix/hub/advattend.py")
    open(unix, "wb").write(win)
    print("[OK] unix hub copy synced byte-identical to windows hub")


if __name__ == "__main__":
    main()
