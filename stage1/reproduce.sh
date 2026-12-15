#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
if [[ ${1:-} == --verify ]]; then
    sha256sum --check --quiet manifest.sha256
    python -m pytest -q
    exit
fi
if [[ ${1:-} == --fresh ]]; then
    # Force recalculation without relying on any saved batch.
    rm -f cache/b[0-9]*.sha256
elif [[ $# != 0 ]]; then
    echo "usage: bash reproduce.sh [--verify|--fresh]" >&2
    exit 2
fi
bash start.sh
bash aux.sh
run_stage review python -u review.py
run_stage report_checks python -u report_cases.py
run_stage detail python detail.py
run_stage spectrum_panels python spectrum_panels.py
run_stage trajectories python -c 'from figures import spectra,dynamics,local,examples; spectra(); dynamics(); local(); examples()'
run_stage figures python -c 'from figures import scans; scans()'
run_stage panels python panels.py
run_stage tables python tables.py
bash compile.sh
run_stage tests python -m pytest -q
python manifest.py
sha256sum --check --quiet manifest.sha256
