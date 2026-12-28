#!/bin/sh
# AdvAttend v2.0.0 hub - Linux/macOS starter
# Console: http://127.0.0.1:9236/ui   Login: admin / admin123
# Auto-run (Linux desktops): python3 tool/unix/hub/advattend.py autorun on
cd "$(dirname "$0")"
echo " AdvAttend hub 2.0.0 - starting..."
echo " Console : http://127.0.0.1:9236/ui"
exec python3 tool/unix/hub/advattend.py serve "$@"
