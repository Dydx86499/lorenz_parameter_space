#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
case "${1:-}" in
  --verify)
    sha256sum --check --quiet manifest.sha256
    python -m pytest -q
    exit ;;
  --fresh)
    rm -f cache/block[125]-[0-4]-*.json cache/random-[0-4]-*.json cache/fresh[0-9]*.json ;;
  '') ;;
  *) echo "usage: bash reproduce.sh [--verify|--fresh]" >&2; exit 2 ;;
esac
bash pilot.sh
run_stage experiment python -u experiment.py
run_stage fresh python -u fresh.py
run_stage evaluate python -u evaluate.py
run_stage figures python figures.py
run_stage tables python tables.py
bash compile.sh
run_stage tests python -m pytest -q
python manifest.py
sha256sum --check --quiet manifest.sha256
