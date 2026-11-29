#!/bin/bash
#SBATCH --job-name=xl2t_bau
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/bau_full.log
#SBATCH --partition=batch
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=100G
#SBATCH --time=0-03:00:00
# Full JRC_BAU regeneration from the Veda workbooks (phase 0 of docs/data/plan.md): the 31 model regions
cd /scratch/ulg/thermlab/squoilin/TIMES
module load releases/2023b Python/3.11.5-GCCcore-13.2.0
export TMPDIR=/scratch/ulg/thermlab/squoilin/TIMES/tmp
rm -rf xl2times-runs/bau_full
/usr/bin/time -v xl2times-venv/bin/xl2times $(cat bau_books.txt) --regions AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK --include_dummy_imports --dd --output_dir xl2times-runs/bau_full
