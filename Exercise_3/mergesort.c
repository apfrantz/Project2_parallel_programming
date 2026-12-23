#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

#define SEED 1234
#define TASK_CUTOFF 10000   // όριο που δεν φτιάχνουμε tasks 

// Συγχωνεύει τα ταξινομημένα a[first..mid) και a[mid..last) 
static void merge(int *a, int *tmp, size_t first, size_t mid, size_t last) {
    size_t i = first, j = mid, k = first;

    while (i < mid && j < last) {
        if (a[j] < a[i]) {
            tmp[k] = a[j];
            j++;
        } else {
            tmp[k] = a[i];
            i++;
        }
        k++;
    }
    while (i < mid) {
        tmp[k] = a[i];
        k++;
        i++;
    }
    while (j < last) {
        tmp[k] = a[j];
        k++;
        j++;
    }

    memcpy(a + first, tmp + first, (last - first) * sizeof(int));
}

static void mergesort_serial(int *a, int *tmp, size_t first, size_t last) {
    if (last - first < 2){
        return;
    }

    size_t mid = first + (last - first) / 2;
    mergesort_serial(a, tmp, first, mid);
    mergesort_serial(a, tmp, mid, last);
    merge(a, tmp, first, mid, last);
}

static void mergesort_parallel(int *a, int *tmp, size_t first, size_t last) {
    if (last - first <= TASK_CUTOFF) {
        mergesort_serial(a, tmp, first, last);
        return;
    }

    size_t mid = first + (last - first) / 2;

    #pragma omp task
    mergesort_parallel(a, tmp, first, mid);

    // το δεξί μισό το κάνει το ίδιο το νήμα 
    mergesort_parallel(a, tmp, mid, last);

    #pragma omp taskwait
    merge(a, tmp, first, mid, last);
}

int main(int argc, char *argv[]) {
    if (argc != 4) {
        fprintf(stderr, "Usage: %s <size> <serial|parallel> <threads>\n", argv[0]);
        return 1;
    }

    long long size = atoll(argv[1]);
    int threads = atoi(argv[3]);
    int parallel = strcmp(argv[2], "parallel") == 0;

    if (size <= 0 || threads <= 0 || (!parallel && strcmp(argv[2], "serial") != 0)) {
        fprintf(stderr, "Invalid arguments\n");
        return 1;
    }

    size_t n = (size_t)size;
    int *a = malloc(n * sizeof(int));
    int *tmp = malloc(n * sizeof(int));
    if (a == NULL || tmp == NULL) {
        perror("malloc");
        free(a);
        free(tmp);
        return 1;
    }

    // ντετερμινιστική αρχικοποίηση: ίδιος πίνακας σε κάθε εκτέλεση 
    srand(SEED);
    long long sum_before = 0;
    for (size_t i = 0; i < n; i++) {
        a[i] = rand();
        sum_before += a[i];
    }
    // "αγγίζουμε" το tmp ώστε τα page faults να μη μετρηθούν στον χρόνο 
    memset(tmp, 0, n * sizeof(int));

    double start = omp_get_wtime();
    if (parallel) {
        #pragma omp parallel num_threads(threads)
        #pragma omp single
        mergesort_parallel(a, tmp, 0, n);
    } else {
        mergesort_serial(a, tmp, 0, n);
    }
    double elapsed = omp_get_wtime() - start;

    // έλεγχος: ταξινομημένος και με το ίδιο άθροισμα 
    long long sum_after = a[0];
    int sorted = 1;
    for (size_t i = 1; i < n; i++) {
        sum_after += a[i];
        if (a[i - 1] > a[i]){
            sorted = 0;
        }
    }
    int ok = sorted && sum_after == sum_before;

    if (ok) {
        printf("Sorted: YES\n");
    } else {
        printf("Sorted: NO\n");
    }
    printf("Time: %.6f\n", elapsed);

    free(a);
    free(tmp);
    if (!ok) {
        return 1;
    }
    return 0;
}
