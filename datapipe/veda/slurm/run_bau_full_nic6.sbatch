#!/bin/bash
#SBATCH --job-name=xl2t_bau
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/bau_full.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=56
#SBATCH --mem-per-cpu=1900M
#SBATCH --time=0-03:00:00
# Full regeneration from the Veda workbooks on nic6 (docs/data/phase0.md): the 31 model regions, ~76 GB
cd /scratch/ulg/thermlab/squoilin/TIMES
source nic6_env.sh
rm -rf xl2times-runs/bau_full
/usr/bin/time -v xl2times-venv/bin/xl2times $(cat bau_books.txt) --regions AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK --include_dummy_imports --dd --output_dir xl2times-runs/bau_full
