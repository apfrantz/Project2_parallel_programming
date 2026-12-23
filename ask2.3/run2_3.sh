#!/bin/bash
# Runs all the experiments of Exercise 2.3 and saves every run in results/results_2_3.csv
#
# Usage: bash run2_3.sh
# The defaults can be changed with environment variables, for example:
#   SIZES="100000" THREADS="1 2" REPS=1 bash run2_3.sh

cd "$(dirname "$0")" || exit 1              # works from any folder

SIZES=${SIZES:-"1000000 10000000 100000000"}
THREADS=${THREADS:-"1 2 4 8"}
REPS=${REPS:-4}
# Cutoff comparison: one size, one number of threads
CUTOFFS=${CUTOFFS:-"10 100 1000 10000 100000 1000000"}
CUT_SIZE=${CUT_SIZE:-10000000}
CUT_THREADS=${CUT_THREADS:-4}

OUT=results/results_2_3.csv
BUILD=$(mktemp -d)                          # the programs are compiled in a temporary folder
trap 'rm -rf "$BUILD"' EXIT

# compile <cutoff>: compiles a copy of ask2_3.c with a different TASK_CUTOFF
compile(){
    sed "s/^#define TASK_CUTOFF .*/#define TASK_CUTOFF $1/" ask2_3.c > "$BUILD/cut_$1.c"
    gcc -O2 -Wall -fopenmp "$BUILD/cut_$1.c" -o "$BUILD/cut_$1" || exit 1
}
gcc -O2 -Wall -fopenmp ask2_3.c -o "$BUILD/ask2_3" || exit 1
CUTOFF=$(awk '$1 == "#define" && $2 == "TASK_CUTOFF" {print $3}' ask2_3.c)

mkdir -p results
[ -f "$OUT" ] && mv "$OUT" "$OUT.old"       # keep the previous results

# Machine details for the report
{
    echo "Date: $(date)"
    echo "Hostname: $(hostname)"
    echo "Load at start: $(uptime)"
    grep PRETTY_NAME /etc/os-release
    echo "Kernel: $(uname -r)"
    gcc --version | head -1
    echo
    lscpu
} > results/system_info.txt

echo "experiment,run,size,mode,threads,cutoff,time" > "$OUT"

# run_one <experiment> <program> <size> <serial|parallel> <threads> <cutoff>
run_one(){
    echo "$1: size=$3 $4 threads=$5 cutoff=$6"
    for run in $(seq 1 "$REPS"); do
        text=$("$2" "$3" "$4" "$5")
        if ! grep -q "Sorted: YES" <<< "$text"; then
            echo "ERROR: the array was not sorted, or the program failed"
            exit 1
        fi
        echo "$1,$run,$3,$4,$5,$6,$(awk '/^Time:/ {print $2}' <<< "$text")" >> "$OUT"
    done
}

for size in $SIZES; do
    run_one sort "$BUILD/ask2_3" "$size" serial 1 "$CUTOFF"
    for t in $THREADS; do
        run_one sort "$BUILD/ask2_3" "$size" parallel "$t" "$CUTOFF"
    done
done
for c in $CUTOFFS; do
    compile "$c"
    run_one cutoff "$BUILD/cut_$c" "$CUT_SIZE" parallel "$CUT_THREADS" "$c"
done

echo "Load at end: $(uptime)" >> results/system_info.txt
echo "Done: $OUT and results/system_info.txt"