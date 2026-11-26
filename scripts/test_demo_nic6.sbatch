#!/bin/bash
# Smoke test of the TIMES-OS install on a compute node: the shipped example DemoS_012, with HiGHS and with Gurobi.
#SBATCH --job-name=timesos_test
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/logs/%x_%j.out
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=1900
#SBATCH --time=0-00:30:00
source $GLOBALSCRATCH/TIMES/nic6_env.sh
cd $TIMESOS
python TIMES.py check
python TIMES.py run models/DemoS_012 --out $TIMES_ROOT/runs_test/highs --quiet
head -12 $TIMES_ROOT/runs_test/highs/DemoS_012/report_DemoS_012.txt
python TIMES.py run models/DemoS_012 --gurobi --threads 8 --out $TIMES_ROOT/runs_test/gurobi --quiet
head -12 $TIMES_ROOT/runs_test/gurobi/DemoS_012/report_DemoS_012.txt
ls -la $TIMES_ROOT/runs_test/gurobi/DemoS_012/
