#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
#  AdvAttendance - Control Tool  (scriptable helper, v2.0.1)
#  by Bit Dream IT - MIT license.
# ------------------------------------------------------------
#  Running it WITHOUT arguments opens THE ONE UI console in the
#  browser (with token auto-login - no password re-typing).
#  Everything else is one-shot subcommands for scripts and repairs:
#
#    python tool.py start            start the hub (detached, hidden)
#    python tool.py stop             stop the hub running on our port
#    python tool.py restart          stop + start (clean)
#    python tool.py status           is the hub answering? + auto-run
#    python tool.py doctor           full self-check
#    python tool.py dashboard        open THE ONE UI console
#    python tool.py autorun on|off   start-at-logon on/off
#    python tool.py service-install|service-remove|service-status
#    python tool.py uninstall        stop hub + remove auto-run
#    python tool.py version
#
#  Windows : the Start Menu shortcut (install-windows.bat) opens the
#            console through this tool.
#  Unix    : python3 tool/tool.py
# ============================================================

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

IS_WIN = sys.platform == "win32"
# CREATE_NO_WINDOW for every console child (netstat / taskkill /
# powershell) - no black-window flashes, also when run from VBS.
HIDE = 0x08000000 if IS_WIN else 0


def _load_hub():
    """Import the hub module (this folder ships next to advattendance.py)."""
    import advattendance
    return advattendance


def _port():
    try:
        return int(_load_hub().CONFIG.get("port", 9236))
    except Exception:
        return 9236


def _health():
    """(ok, info_dict) from the running hub."""
    url = "http://127.0.0.1:%d/health" % _port()
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return True, json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return False, None


def hub_running():
    ok, _ = _health()
    return ok


def _port_pid():
    """PID of whatever LISTENS on our port ([] = nobody)."""
    try:
        if IS_WIN:
            r = subprocess.run(
                ["netstat", "-aon", "-p", "TCP"], capture_output=True,
                text=True, timeout=10, creationflags=HIDE)
            pids = []
            for line in (r.stdout or "").splitlines():
                if ":%d " % _port() in line and "LISTENING" in line.upper():
                    parts = line.split()
                    if parts and parts[-1].isdigit():
                        pids.append(int(parts[-1]))
            return sorted(set(pids))
        r = subprocess.run(["ss", "-ltnp"], capture_output=True,
                           text=True, timeout=10)
        pids = []
        for line in (r.stdout or "").splitlines():
            if ":%d " % _port() in line:
                for tok in line.replace(",", " ").split():
                    if tok.startswith("pid="):
                        pids.append(int(tok[4:]))
        return sorted(set(pids))
    except Exception:
        return []


def _stop_port_pids():
    """Kill the process(es) holding our port. Returns how many."""
    pids = _port_pid()
    me = os.getpid()
    for pid in pids:
        if pid == me or pid <= 4:
            continue
        try:
            if IS_WIN:
                subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                               creationflags=HIDE,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=15)
            else:
                subprocess.run(["kill", "-9", str(pid)],
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=15)
            print("[OK] stopped old hub process (pid %d)" % pid)
        except Exception as e:
            print("[!] could not stop pid %d: %s" % (pid, e))
    return len(pids)


def start_hub(wait=True):
    """Start the hub DETACHED (hidden on Windows). Returns True when the
    port answers (or already answered)."""
    if hub_running():
        return True
    hub = _load_hub()
    script = os.path.join(hub.hub_dir(), "advattendance.py")
    cmd = [sys.executable, script, "serve"]
    try:
        if IS_WIN:
            det = 0x00000008 | 0x00000200          # DETACHED_PROCESS|NEW_GROUP
            subprocess.Popen(cmd, creationflags=det, cwd=hub.hub_dir(),
                             stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(cmd, cwd=hub.hub_dir(),
                             stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             start_new_session=True)
    except Exception as e:
        print("[X] cannot start the hub: %s" % e)
        return False
    if wait:
        for _ in range(60):                        # ~15 s
            time.sleep(0.25)
            if hub_running():
                return True
    return hub_running()


def dashboard_url():
    """Console url with the bootstrap token (?token= auto-login)."""
    try:
        return _load_hub().console_url(with_token=True)
    except Exception:
        return "http://127.0.0.1:%d/ui" % _port()


def open_dashboard():
    url = dashboard_url()
    if not hub_running():
        print("[i] hub not running - starting it ...")
        if not start_hub():
            print("[!] hub did not answer yet - opening the page anyway.")
    webbrowser.open(url)
    print("[OK] console open: %s" % url)
    return 0


def cmd_status():
    ok, info = _health()
    hub = _load_hub()
    print("AdvAttendance v%s - status" % hub.VERSION)
    if ok:
        print("  hub      : RUNNING on port %d (v%s, uptime %ss)"
              % (_port(), info.get("version"), info.get("uptime_sec")))
        print("  devices  : %d online" % info.get("devices_online", 0))
        print("  console  : %s" % hub.console_url(with_token=False))
    else:
        print("  hub      : not running (python tool/tool.py start)")
    auto = hub.autostart_enabled()
    print("  auto-run : %s" % ("ON - %s" % hub.autostart_path()
                                if auto else "off (tool.py autorun on)"))
    if IS_WIN:
        print("  service  : %s" % hub.service_state()["state"])
    return 0 if ok else 1


def cmd_restart():
    print("[..] restarting the hub ...")
    stopped = _stop_port_pids()
    if stopped:
        time.sleep(1.0)                            # let the port drain
    if start_hub():
        print("[OK] hub is back up: %s" %
              _load_hub().console_url(with_token=False))
        return 0
    print("[X] hub did not come back - check hub.log in the data dir")
    return 1


def cmd_stop():
    n = _stop_port_pids()
    if n:
        print("[OK] hub stopped (%d process on port %d)" % (n, _port()))
        return 0
    print("[i] nothing was listening on port %d" % _port())
    return 0


def cmd_doctor():
    hub = _load_hub()
    hub.DBH = hub.DB()
    hub.seed_demo_data()
    r = hub.run_doctor()
    print("%s v%s - doctor" % (hub.APP, hub.VERSION))
    print("  data dir : %s" % r["data_dir"])
    print("  port     : %d" % r["port"])
    for c in r["checks"]:
        mark = "OK  " if c["ok"] else "FAIL"
        print("  [%s] %-34s %s" % (mark, c["name"], c["detail"]))
    print("")
    print("  overall  : %s" % ("ALL OK" if r["ok"] else "ISSUES FOUND"))
    return 0 if r["ok"] else 1


def cmd_autorun(enable):
    hub = _load_hub()
    if hub.autostart_path() is None:
        print("[X] auto-run is not supported on this platform")
        return 1
    state = hub.autostart_set(bool(enable))
    print("Start at logon: %s" % ("ON - %s" % hub.autostart_path()
                                  if state else "OFF"))
    return 0 if state == bool(enable) else 1


def cmd_uninstall():
    hub = _load_hub()
    print("[..] removing AdvAttendance from this machine ...")
    print("  1) stop the hub")
    _stop_port_pids()
    print("  2) remove the start-at-logon auto-run")
    if hub.autostart_enabled():
        hub.autostart_set(False)
    print("[OK] done. The program files stay in place - delete the folder")
    print("     to remove them completely. Data (SQLite) lives in:")
    print("     %s" % hub.DATA_DIR)
    return 0


def main(argv):
    cmd = argv[0].lower() if argv else "dashboard"
    if cmd in ("dashboard", "open", "console", "ui"):
        return open_dashboard()
    if cmd == "start":
        if start_hub():
            print("[OK] hub running on port %d" % _port())
            return 0
        print("[X] hub did not answer - run it in a window first:")
        print("    python tool/advattendance.py serve   (or run_hub.bat)")
        return 1
    if cmd == "stop":
        return cmd_stop()
    if cmd == "restart":
        return cmd_restart()
    if cmd == "status":
        return cmd_status()
    if cmd == "doctor":
        return cmd_doctor()
    if cmd == "autorun" and len(argv) > 1:
        want = argv[1].lower() in ("on", "1", "true", "yes")
        return cmd_autorun(want)
    if cmd == "autorun":
        print("usage: python tool.py autorun on|off")
        return 1
    if cmd == "service-install":
        return _load_hub().cmd_service("install")
    if cmd == "service-remove":
        return _load_hub().cmd_service("remove")
    if cmd == "service-status":
        return _load_hub().cmd_service("status")
    if cmd in ("uninstall", "remove"):
        return cmd_uninstall()
    if cmd in ("version", "-v", "--version"):
        print("AdvAttendance control tool v%s" % _load_hub().VERSION)
        return 0
    if cmd in ("help", "-h", "--help"):
        print(__doc__)
        return 0
    print("[X] unknown command: %s (try: help)" % cmd)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
