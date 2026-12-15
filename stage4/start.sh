#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
# Keep the lock across preflight and training, even when launched from a different terminal.
exec 9>cache/stage4.lock
flock -n 9 || { echo "another stage 4 job holds the lock"; exit 1; }
if [[ ${1:-} == --fresh ]]; then
  rm -f cache/official/*.sha256
fi
bash pilot.sh
run_stage pilot python -m pytest -q tests/test_pilot.py
run_stage train python -u guard.py python -u train.py
