#!/bin/sh
set -eu
npm run build
python -m unittest discover -s tests -v
temp=$(mktemp -d)
SIGNAL_DB="$temp/history.db" python -m uvicorn api:app --port 8746 >"$temp/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -rf "$temp"' EXIT
python - <<'PY'
from time import sleep
import urllib.request
for _ in range(60):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8746/history',timeout=1) as r:
            assert r.read()==b'[]'
        break
    except OSError:
        sleep(.2)
else:
    raise RuntimeError('Server did not start')
PY
python tests/browser.py
