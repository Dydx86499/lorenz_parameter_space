set -eu
source env.sh
run_stage limits python -u limits.py
run_stage probes python -u probes.py
run_stage transients python -u transients.py
