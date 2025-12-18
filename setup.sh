#!/bin/bash

# modify this script for easy setup
#source #path to spack's env.sh
#spack load #python 
#spack load difftastic
#spack load #openjdk
#export DFT_UNSTABLE=yes
#export PATH=<path to CIVL trunk path>/bin:$PATH


#e.g.,
source /work/LAS/jannesar-lab/jshim/spack/share/spack/setup-env.sh
spack load python/htrgbnp
spack load difftastic
module load openjdk/17.0.5_8-5pdrwz2
export DFT_UNSTABLE=yes
export PATH=/work/LAS/jannesar-lab/jshim/CIVL-trunk_5998/bin:$PATH