#!/bin/bash
# Runs all the experiments of Exercise 2.1 and saves every run in results/results_2_1.csv
#
# Usage:
#   ./run2_1.sh                                   (OpenMP only)
#   PTHREADS_BIN=path/to/ask1_1 ./run_2_1.sh       (also runs the Pthreads program of Exercise 1.1)
#
# The defaults can be changed the same way, for example:
#   N_LIST="50 128" THREADS="1 2" REPS=1 ./run2_1.sh

N_LIST=${N_LIST:-"50 128 256 512 1024"}
P_LIST=${P_LIST:-"64 96 100"}
THREADS=${THREADS:-"1 2 4 8"}
REPS=${REPS:-4}
SCHED_B=${SCHED_B:-"dynamic,8"}             # schedule for the main Part B runs
# Schedule comparison (Part B): one n, one p, one number of threads
SCHEDULES="static static,8 dynamic,8 guided"
SCHED_N=${SCHED_N:-1024}
SCHED_P=${SCHED_P:-100}
SCHED_THREADS=${SCHED_THREADS:-4}

OUT=results/results_2_1.csv

gcc -O2 -Wall -fopenmp ask2_1.c -o ask2_1 -lm || exit 1
gcc -O2 -Wall -fopenmp ask2_1b.c -o ask2_1b -lm || exit 1
if [ -n "$PTHREADS_BIN" ] && [ ! -x "$PTHREADS_BIN" ]; then
    echo "PTHREADS_BIN=$PTHREADS_BIN is not an executable file"
    exit 1
fi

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

echo "experiment,schedule,run,n,p,threads,init_time,serial_time,parallel_time,ok" > "$OUT"

# run_one <experiment> <schedule> <program> <n> <p> <threads>
run_one(){
    for run in $(seq 1 "$REPS"); do
        line=$(OMP_SCHEDULE="$2" "$3" "$4" "$5" "$6" | grep '^CSV,')
        if [ -z "$line" ]; then
            echo "ERROR: $3 $4 $5 $6 gave no result"
            exit 1
        fi
        # Program output: CSV,n,p,threads,init,serial,parallel,speedup,ok
        IFS=, read -r _ n p t init serial parallel _ ok <<< "$line"
        [ "$ok" = 1 ] || echo "WARNING: verification FAILED for $3 $4 $5 $6"
        echo "$1,${2/,/-},$run,$n,$p,$t,$init,$serial,$parallel,$ok" >> "$OUT"
    done
}

# run_all <experiment> <schedule> <program>
run_all(){
    for n in $N_LIST; do
        for p in $P_LIST; do
            for t in $THREADS; do
                echo "$1: n=$n p=$p threads=$t"
                run_one "$1" "$2" "$3" "$n" "$p" "$t"
            done
        done
    done
}

run_all A static ./ask2_1
run_all B "$SCHED_B" ./ask2_1b
for s in $SCHEDULES; do
    echo "schedule comparison: $s"
    run_one schedule "$s" ./ask2_1b "$SCHED_N" "$SCHED_P" "$SCHED_THREADS"
done
if [ -n "$PTHREADS_BIN" ]; then
    run_all pthreads static "$PTHREADS_BIN"     # the schedule has no effect on Pthreads
fi

echo "Load at end: $(uptime)" >> results/system_info.txt
echo "Done: $OUT and results/system_info.txt"