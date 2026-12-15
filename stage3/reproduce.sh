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
    rm -f cache/*.sha256 ;;
  '') ;;
  *) echo "usage: bash reproduce.sh [--verify|--fresh]" >&2; exit 2 ;;
esac
bash pilot.sh
run_stage initial python -u sweep.py
run_stage verify python -u verify.py
run_stage aux python -u aux.py
run_stage analyze python -u analyze.py
run_stage figures python figures.py
run_stage tables python tables.py
bash compile.sh
run_stage tests python -m pytest -q
python manifest.py
sha256sum --check --quiet manifest.sha256
