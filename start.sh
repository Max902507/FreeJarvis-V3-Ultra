#!/bin/sh
# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
# Start unter Mac und Linux:  sh start.sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then exec python3 -m jarvis "$@"; fi
if command -v python >/dev/null 2>&1; then exec python -m jarvis "$@"; fi
echo "Python wurde nicht gefunden. Bitte Python 3.8 oder neuer installieren: https://www.python.org"
exit 1
