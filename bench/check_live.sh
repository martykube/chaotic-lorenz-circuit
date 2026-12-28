#!/bin/bash
# CI check: live.py --fake (README "Live view") serves its page and streams data from the simulated board.
set -euo pipefail
cd "$(dirname "$0")"
python live.py --fake --http 8799 > /tmp/live.log 2>&1 & pid=$!
trap 'kill $pid 2>/dev/null || true' EXIT
for i in $(seq 60); do curl -sf http://localhost:8799/ > /tmp/live.html && break; sleep 1; done
grep -q 'Chaotic' /tmp/live.html || { cat /tmp/live.log; echo 'FAILED: no page'; exit 1; }
sleep 3; n=$(curl -sf http://localhost:8799/data/0 | wc -c)
echo "page served; /data/0 returned $n bytes"
[ "$n" -gt 1000 ] || { cat /tmp/live.log; echo 'FAILED: no data from the simulated board'; exit 1; }
echo 'ok: live view runs on the simulated board'
