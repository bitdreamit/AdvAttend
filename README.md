# AdvAttend v2.2.5

World-class attendance MIDDLEWARE:

    multiple devices  <=>  AdvAttend  <=>  your website (http/https
    (ZKTeco pull + push,                         or fully offline - the
    API sources, simulator)                      outbox queues and retries)

Biometric attendance hub (human + AI bot check-in devices) with an
embedded web console, SQLite storage and auto-start. Built on the
**AdvPrint pattern** (extension skipped).

## The tree (AdvPrint pattern)

    tool/windows/hub/    the hub + console + tray (Windows copy)
    tool/unix/hub/       byte-identical copy (synced by the build)
    installer/runtime/   embedded Python 3.11 (Windows) - no install needed
    installer/setup.nsi  NSIS Setup EXE script (the AdvPrint pattern)
    installer/sfx/       official 7-Zip SFX module (no-NSIS fallback)
    install/             install-windows.bat, setup-run.bat,
                         install-unix.sh, START-*.vbs, hub-stop.ps1
    tool/devicesync.py   standalone device bridge (pyzk based, optional)
    scripts/             build-all.py, embed_console.py, smoke_test.py
    docs/                BUILD-WINDOWS.md, API.md, user-guide.html

## Use it

**Windows - the easy way:** run `AdvAttend-Setup-v2.0.2.exe`
(one file: installs, auto-runs at logon, opens the console - no Python
needed, no admin rights). Undo: `install\UNINSTALL-WINDOWS.bat`.

**Portable:** unzip, double-click `run_hub.bat` (or
`install\install-windows.bat` to register auto-run + Start Menu).

**Linux / macOS:** `sh install/install-unix.sh` (auto-start, health
check) - or on Debian/Ubuntu: `sudo dpkg -i AdvAttend-v2.0.2.deb`
then `advattend setup`.

**Console:** http://127.0.0.1:9236/ui - first login `admin` / `admin123`.
Three themes, Ctrl+K quick search, a Live sync screen (real middleware
events) and - in the Connect tab - the **Website relay** card: set your
website receiver URL + token, tick Enable, and every punch flows to
your site; when the site is down the punches wait in the **Outbox**
(SQLite) and retry automatically.

## New in v2.2.5 - connect & manage from any phone or PC

- **Home QR code + token pass** (the AdvPrint way): Dashboard card
  "Connect from mobile" shows the hub's LAN address + QR. One tap on
  "Pass token to my phone" creates a single-use 10-minute pairing pass;
  scan it (or open the pair link) and the console opens on the phone
  already logged in - no password typing. Stop any pass with one click;
  everything is audited.
- **Same network, no restriction:** phones / tablets / other PCs open
  `http://<pc-ip>:9236/ui` with full rights. Optional: restrict the
  console to specific IPs in Settings > Access from the network (empty
  = everyone; device push `/iclock` and 127.0.0.1 always allowed).
- **Mobile-friendly UI:** every table scrolls inside its card on small
  screens; the layout reflows to one column on phones.
- Pure-stdlib QR engine in the hub (`GET /api/qr.svg?d=...`) - offline,
  no CDN, verified against a reference QR library and a real reader.

## Build (one command)

    Windows:  build.cmd        (checks Python + NSIS, builds exe+deb+sums;
                                install NSIS first: winget install NSIS.NSIS
                                for the proper Windows installer)
    Anywhere: python3 scripts/build-all.py   (or: sh build.sh)

Steps: sync hub copies -> embed console -> compile gate -> live smoke
(includes the website-relay loop against a mock website) -> stage ->
**Setup EXE** (NSIS if makensis exists - the AdvPrint way; otherwise
the shipped 7-Zip SFX module) -> **.deb** -> SHA256SUMS.
dist/ contains EXACTLY the two installers - no zips.
MIT licensed - Bit Dream IT.
