# Source this on nic6 before any TIMES-OS command: modules, paths and temp dirs (everything on $GLOBALSCRATCH).
module purge >/dev/null 2>&1
module load releases/2025b Python/3.13.5-GCCcore-14.3.0 Julia/1.12.6 Gurobi/13.0.1-GCCcore-14.3.0 >/dev/null 2>&1
export TIMES_ROOT=$GLOBALSCRATCH/TIMES
export TIMESOS=$TIMES_ROOT/TIMES-OS
export MODELS=$TIMES_ROOT/TIMES-OS-models
export TMPDIR=$TIMES_ROOT/tmp
export PIP_CACHE_DIR=$TIMES_ROOT/cache/pip
export XDG_CACHE_HOME=$TIMES_ROOT/cache
export JULIA_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
mkdir -p $TMPDIR $PIP_CACHE_DIR
