"""AdvAttend Server — Android entry point.

The SAME pure-stdlib hub that runs on Windows/Unix, now as an Android
app. This file is the APK's main.py:

    1. points ADVATT_DATA at the phone's storage (AdvAttend/ folder),
    2. imports the hub (advattend.py sits next to this file in the
       APK) and starts the HTTP server in a background thread,
    3. opens the console in the phone's browser (http://127.0.0.1:9236/ui)
       via an Android Intent (pyjnius, best effort).

Everything else works exactly like the desktop hub: same SQLite
database, same console, same devices/relay/API — and the phone can
be the offline collector or the server (it IS the server here).

Build:  see tool/android/README.md (buildozer android debug)
"""
import os
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def _data_dir():
    """The hub's data dir on Android: <external storage>/AdvAttend."""
    # kivy/p4a app storage first (always writable), then classic paths
    try:
        from android.storage import primary_external_storage_path
        base = os.path.join(primary_external_storage_path(), "AdvAttend")
    except Exception:
        base = os.path.join(
            os.environ.get("EXTERNAL_STORAGE",
                           "/storage/emulated/0"), "AdvAttend")
    if hasattr(sys, "getandroidapiversion"):  # p4a runtime
        try:
            from android.storage import app_storage_path  # noqa: F401
        except Exception:
            pass
    try:
        os.makedirs(base, exist_ok=True)
    except Exception:
        base = os.path.join(os.path.expanduser("~"), ".advattend")
        os.makedirs(base, exist_ok=True)
    return base


def _open_console(url):
    """Open the console in the phone's browser (best effort)."""
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))
        intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        PythonActivity.mActivity.startActivity(intent)
    except Exception:
        # no pyjnius / no activity (service-only build): the console is
        # always reachable manually at http://127.0.0.1:9236/ui
        pass


def main():
    os.environ["ADVATT_DATA"] = _data_dir()
    print("[advattend-android] data dir:", os.environ["ADVATT_DATA"])

    # console.html next to the hub inside the APK
    os.chdir(HERE)

    import advattend  # the hub module (advattend.py + console.html)

    url = "http://127.0.0.1:%s/ui" % os.environ.get(
        "ADVATT_PORT", getattr(advattend, "DEFAULT_PORT", 9236))

    def serve():
        try:
            advattend.main(["serve", os.environ.get("ADVATT_PORT", "")])
        except SystemExit:
            pass
        except Exception:
            traceback.print_exc()

    t = threading.Thread(target=serve, name="advattend-hub", daemon=True)
    t.start()

    # wait for the port to answer, then open the browser
    import socket
    for _ in range(120):  # up to 60s
        try:
            s = socket.create_connection(("127.0.0.1",
                int(os.environ.get("ADVATT_PORT", 9236))), timeout=1)
            s.close()
            break
        except OSError:
            time.sleep(0.5)

    print("[advattend-android] hub live at", url)
    _open_console(url)

    # keep the process alive (service apps must not return)
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
