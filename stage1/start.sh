set -eu
source env.sh
(date -Is; pwd; lscpu; python -V; which python; xelatex --version; python -m pip list | grep -Ei '^(numpy|numba|scipy|pandas|PyYAML|matplotlib |pytest |llvmlite)'; env | grep -E '_NUM_THREADS=') >logs/environment.log
run_stage pilot python -m pytest -q -s tests/test_{core,equilibria,lorenz,lyapunov}.py
run_stage scan python -u scan.py
