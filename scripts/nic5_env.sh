# Source this on nic5 before any TIMES-OS command: modules, paths and temp dirs (everything on the scratch).
module purge >/dev/null 2>&1
module load releases/2023b Python/3.11.5-GCCcore-13.2.0 Julia/1.11.7-linux-x86_64 Gurobi/12.0.0-GCCcore-13.2.0 >/dev/null 2>&1
export TIMES_ROOT=/scratch/ulg/thermlab/squoilin/TIMES
export TIMESOS=$TIMES_ROOT/TIMES-OS
export MODELS=$TIMES_ROOT/TIMES-OS-models
export TMPDIR=$TIMES_ROOT/tmp
export PIP_CACHE_DIR=$TIMES_ROOT/cache/pip
export XDG_CACHE_HOME=$TIMES_ROOT/cache
export JULIA_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
