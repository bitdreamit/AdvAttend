#!/bin/sh
# ============================================================
#  AdvAttend v2.3.16 - one-click setup for Linux / macOS
#  (the Unix counterpart of install-windows.bat / the Setup.exe)
#
#    sh install/install-unix.sh            install + auto-run + start
#    sh install/install-unix.sh --uninstall   remove auto-run + stop
#
#  What it does:
#    1. stops any old hub holding port 9236
#    2. finds python3 (>= 3.9) - the only dependency
#    3. registers AUTO-START at login
#       (Linux desktop: ~/.config/autostart/advattend.desktop)
#    4. starts the hub now (nohup, background) and health-checks it
#    5. prints the console URL (login admin / admin123)
#  Data lives in ~/.advattend/.  MIT licensed - Bit Dream IT
# ============================================================
BASE="`cd \"\`dirname \"$0\"\`/..\" && pwd`"
HUBPY="$BASE/tool/unix/hub/advattend.py"
PORT=9236
CONF="$HOME/.advattend"
DESK="$HOME/.config/autostart/advattend.desktop"

if [ "$1" = "--uninstall" ]; then
  echo "[..] Stopping the hub ..."
  pkill -f "advattend.py serve" 2>/dev/null && echo "[OK] Hub stopped" || echo "[OK] Hub was not running"
  if [ -f "$DESK" ]; then rm -f "$DESK"; echo "[OK] Auto-start removed ($DESK)"; fi
  echo "[OK] AdvAttend uninstalled. Data kept in $CONF"
  echo "     Delete it manually if you want:  rm -rf \"$CONF\""
  exit 0
fi

echo ""
echo "  =============================================="
echo "   AdvAttend  -  one-click setup (Unix)"
echo "  =============================================="
echo "[..] Stopping any old hub on port $PORT ..."
pkill -f "advattend.py serve" 2>/dev/null; sleep 1

# ---- v2.2.5 upgrade-aware: announce + safety-copy the data -----------
# An upgrade on Unix = replace this package folder and run this
# script again. Data lives OUTSIDE the folder (in ~/.advattend) and
# is ALWAYS kept. The safety copy survives even a broken upgrade.
if [ -f "$CONF/config.json" ] || [ -f "$CONF/attendance.db" ]; then
  BK="$CONF/upgrade-backup"
  mkdir -p "$BK"
  for f in config.json attendance.db attendance.db-wal attendance.db-shm; do
    [ -f "$CONF/$f" ] && cp "$CONF/$f" "$BK/" 2>/dev/null
  done
  echo "[OK] Existing AdvAttend data found - UPGRADING in place"
  echo "     Employees, shifts, punches and reports are KEPT"
  echo "     Safety copy saved to: $BK"
fi

# ---- python3 (the ONLY dependency) --------------------------------
PY=""
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
fi
if [ -z "$PY" ]; then
  echo "[X] python3 not found - install Python 3.9+ and re-run."
  exit 1
fi
"$PY" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,9) else 1)" || {
  echo "[X] Python 3.9+ required - found: $($PY -V 2>&1)"; exit 1; }
echo "[OK] Python found:  $($PY -V 2>&1)"

# ---- files exist ---------------------------------------------------
if [ ! -f "$HUBPY" ]; then
  echo "[X] Not run from the package: $HUBPY is missing."
  echo "    Keep the package folder together and re-run."
  exit 1
fi

# ---- auto-start at login (Linux desktop sessions) ------------------
if [ -d "$HOME/.config/autostart" ]; then
  mkdir -p "$HOME/.config/autostart"
  cat > "$DESK" << DESK
[Desktop Entry]
Type=Application
Version=1.0
Name=AdvAttend
Comment=Biometric attendance hub (auto-start at logon)
Exec=$PY $HUBPY serve
Icon=$BASE/tool/unix/hub/advattend.ico
Terminal=false
X-GNOME-Autostart-enabled=true
DESK
  echo "[OK] Auto-start registered: $DESK"
else
  echo "[i] No XDG autostart dir - add the hub to your service manager:"
  echo "    $PY $HUBPY serve"
fi

# ---- start the hub now, background ---------------------------------
mkdir -p "$CONF"
echo "[..] Starting the hub on http://127.0.0.1:$PORT ..."
nohup "$PY" "$HUBPY" serve >> "$CONF/hub.log" 2>&1 &
HUBPID=$!

# ---- health check (python - always present) ------------------------
UP=""
for i in 1 2 3 4 5 6 7 8; do
  sleep 1
  if "$PY" -c "
import urllib.request,sys
try:
    sys.exit(0 if b'version' in urllib.request.urlopen('http://127.0.0.1:$PORT/health', timeout=2).read() else 1)
except Exception:
    sys.exit(1)" 2>/dev/null; then UP=1; break; fi
done
if [ -n "$UP" ]; then
  echo "[OK] Hub is running (pid $HUBPID) - health check passed"
  echo ""
  echo "   Console :  http://127.0.0.1:$PORT/ui"
  echo "   Login   :  admin / admin123   (first time)"
  echo "   Data    :  $CONF/attendance.db"
  echo "   Log     :  $CONF/hub.log"
  echo "   Stop    :  pkill -f advattend.py serve"
  echo ""
  command -v xdg-open >/dev/null 2>&1 && xdg-open "http://127.0.0.1:$PORT/ui" 2>/dev/null || true
  command -v open >/dev/null 2>&1 && open "http://127.0.0.1:$PORT/ui" 2>/dev/null || true
else
  echo "[!] Health check FAILED - read the log:"
  echo "    tail -20 $CONF/hub.log"
  exit 1
fi
exit 0
