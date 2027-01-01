# AdvAttend Server — Android app (APK)

The **same pure-Python (stdlib-only) hub** that runs on Windows and
Unix, packaged as an Android app. Your phone becomes the AdvAttend
server: hub, SQLite database, device pull/push, relay, the whole
console — at `http://127.0.0.1:9236/ui`, on the phone or any device
on the same Wi-Fi.

```
phone (this APK) = AdvAttend hub
   |  http://127.0.0.1:9236/ui   <- open on the phone itself
   |  http://<phone-wifi-ip>:9236/ui <- open from any PC / tablet
   v
 devices -> punches -> relay to your school/HR site
```

## What's in this folder

| File | What |
|---|---|
| `main.py` | Android entry: sets `ADVATT_DATA` to `<storage>/AdvAttend`, imports the hub (`advattend.py`), serves in a thread, opens the console in the browser |
| `buildozer.spec` | The APK build spec (service_only bootstrap, python3 + pyjnius, INTERNET + storage permissions) |
| `advattend.py`, `console.html` | Copied in by `scripts/build-all.py` step 9 — the exact hub that ships for Windows/Unix (never edit this copy) |

## Build the APK (one-time setup, any Linux/WSL/macOS machine)

```bash
sudo apt install -y python3-pip openjdk-17-jdk unzip git zip
pip3 install buildozer cython
# (also needed once): the Android SDK/NDK - buildozer downloads them on
# the first `buildozer android debug` automatically (~2 GB)

cd tool/android
buildozer android debug
# -> bin/AdvAttend-2.3.16-debug.apk
```

Install on the phone: copy the APK over (USB/Drive) → open it → allow
"install unknown apps" → AdvAttend appears. Or while connected:

```bash
adb install bin/AdvAttend-2.3.16-debug.apk
```

## Use

1. Launch **AdvAttend** — the hub starts and the browser opens the
   console (`admin / admin123`, change it!).
2. The database lives in the phone's `AdvAttend/` folder — it survives
   app restarts and can be copied to a PC (full backup zip included).
3. Devices can point at the phone: set the device's ADMS server URL to
   `http://<phone-ip>:9236/iclock/cdata` (the console shows the real IP).
4. Everything else is identical to the desktop hub: users, groups,
   shifts, relay to the school site, offline outbox, reports.

Notes:
- Android kills background apps to save battery: if the hub stops,
  reopen the app (a foreground service notification keeps it alive
  while open; for 24/7 use, disable battery optimisation for AdvAttend).
- `adb logcat | grep advattend` shows the hub log.

## From the repo root (builds everything, including this)

```bash
python scripts/build-all.py        # Windows EXE + deb + android project (+ APK if buildozer present)
```

The Android step stages `tool/android/` with the current hub into
`dist/android/`, and — if `buildozer` is installed — builds the APK
straight into `dist/`.
