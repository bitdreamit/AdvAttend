#!/bin/sh
# ============================================================
#  AdvAttend v2.3.16 - one-command build (Linux / macOS)
#
#      sh build.sh            full: smoke + exe(SFX) + deb + sums
#      sh build.sh --skip-smoke   skip the live smoke test
#
#  Produces in dist/:
#    AdvAttend-Setup-v2.3.16.exe  (7-Zip SFX; for a real installer
#                                 run makensis installer/setup.nsi)
#    AdvAttend-v2.3.16.deb        (pure-Python deb - no dpkg-deb needed)
#    android/                   (APK project; the APK itself when buildozer exists)
#    SHA256SUMS-2.3.16.txt
#
#  Optional extras (used when present):
#    makensis (apt install nsis)  -> NSIS Setup EXE instead of SFX
#    pip install py7zr            -> SFX payload without 7z binary
# ============================================================
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
    echo "[X] python3 not found - install Python 3.9+ first"
    exit 1
fi
echo "[OK] Python: $(python3 --version 2>&1)"

if command -v makensis >/dev/null 2>&1; then
    echo "[OK] NSIS found - Setup EXE will be a proper installer"
else
    echo "[i] makensis not found - SFX fallback will be used"
    echo "    (apt install nsis  for the real Windows installer)"
fi

echo "Building..."
python3 scripts/build-all.py "$@" || { echo "[X] BUILD FAILED"; exit 1; }

echo
echo "DONE - artifacts in dist/:"
ls -la dist/
exit 0
