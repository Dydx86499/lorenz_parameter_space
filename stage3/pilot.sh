set -eu
source env.sh
(date -Is; pwd; lscpu; python -V; which python; xelatex --version; python -c 'from importlib.metadata import version
for name in "numpy scipy pandas numba llvmlite PyYAML matplotlib pytest".split():print(name,version(name))'; env | grep _NUM_THREADS; sha256sum ../stage1/results/{reviewed,attempts}.csv) >logs/environment.log
run_stage pilot python -m pytest -q tests/test_pilot.py tests/test_equilibria.py tests/test_lorenz.py tests/test_lyapunov.py
