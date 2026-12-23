#!/bin/bash
# Κάθε πείραμα 4 φορές, μέσοι όροι σε results.csv
make || exit 1
echo "n,sparsity,iters,threads,build_serial,build_parallel,csc_serial,csc_parallel,dense_serial,dense_parallel" > results.csv

run() {
    out=""
    for r in 1 2 3 4; do
        res=$(./ask2_2 "$1" "$2" "$3" "$4") || { echo "FAILED: $*"; exit 1; }
        out="$out$res"$'\n'
    done
    avg=$(echo "$out" | awk '
        /^(build|csc|dense)_/ { s[$1] += $2 }
        END {
            printf "%.6f,%.6f,%.6f,", s["build_serial"]/4, s["build_parallel"]/4, s["csc_serial"]/4
            printf "%.6f,%.6f,%.6f", s["csc_parallel"]/4, s["dense_serial"]/4, s["dense_parallel"]/4
        }')
    echo "$1,$2,$3,$4,$avg" | tee -a results.csv
}

# αλλάζουμε μία παράμετρο τη φορά
for t in 1 2 4 8 16; do run 10000 90 10 $t; done
for n in 1000 2000 5000; do run $n 90 10 4; done
for s in 0 50 75 95 99; do run 10000 $s 10 4; done
for it in 1 5 20; do run 10000 90 $it 4; done
