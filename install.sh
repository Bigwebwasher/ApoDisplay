#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if (( EUID != 0 )); then
    exec sudo -- /usr/bin/python3 -I "$PWD/deploy/setup.py" "$@"
fi
exec /usr/bin/python3 -I deploy/setup.py "$@"
