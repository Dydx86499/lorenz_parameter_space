#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
case "${1:-}" in
  --verify)
    sha256sum --quiet --check manifest.sha256
    python -m pytest -q
    exit ;;
  --fresh|'') ;;
  *) echo "usage: bash reproduce.sh [--verify|--fresh]" >&2; exit 2 ;;
esac
exec 8>cache/reproduce.lock
flock -n 8 || { echo 'another reproduction is running'; exit 1; }
if [[ ${1:-} == --fresh ]]; then
  rm -f cache/fresh_*.sha256
fi
bash start.sh "$@"
run_stage audit python -u audit.py
run_stage fresh python -u fresh.py
run_stage source_tests python -m pytest -q tests/test_sources.py
run_stage milestones python -u milestones.py
run_stage recheck python -u recheck.py
run_stage evaluate python -u evaluate.py
run_stage example python -u example.py
run_stage figures python figures.py
run_stage tables python tables.py
bash compile.sh
run_stage tests python -m pytest -q
python manifest.py
sha256sum --quiet --check manifest.sha256
