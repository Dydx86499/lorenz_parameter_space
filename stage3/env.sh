export PATH=/home/vlm/anaconda3/bin:$PATH
export XDG_CACHE_HOME="$PWD/cache/fonts"
export PYTHONPATH="$(cd .. && pwd)" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLCONFIGDIR="$PYTHONPATH/.mpl" MPLBACKEND=Agg
mkdir -p logs results cache figures models
run_stage(){
  local log=$1
  shift
  ( date -Is; printf '%q ' "$@"; echo; /usr/bin/time -v "$@" ) > "logs/$log.log" 2>&1
}
