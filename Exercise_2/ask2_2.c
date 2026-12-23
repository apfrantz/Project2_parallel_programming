#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

typedef unsigned long long u64;

// Ο αραιός πίνακας σε μορφή CSC
typedef struct {
    int *values; // μη μηδενικές τιμές αρχικού πίνακα
    int *rows; // σε ποια γραμμή είναι η κάθε τιμή
    int *col_ptr; // από ποια θέση ξεκινάει κάθε στήλη (n+1 θέσεις)
    int nnz; // πόσα είναι τα μη μηδενικά 
} CSC;

// δεσμεύει τους values και rows, αφού έχουμε βρει το nnz
static void alloc_values(CSC *m) {
    // +1 για να μη ζητήσουμε 0 bytes όταν όλα είναι μηδέν
    m->values = malloc((m->nnz + 1) * sizeof(int));
    m->rows = malloc((m->nnz + 1) * sizeof(int));
    if (m->values == NULL || m->rows == NULL) {
        perror("malloc");
        exit(1);
    }
}

static CSC build_serial(const int *A, int n) {
    CSC m;
    m.col_ptr = calloc(n + 1, sizeof(int));  // γεμάτος μηδενικά
    if (m.col_ptr == NULL) {
        perror("calloc");
        exit(1);
    }

    // μετράμε τα μη μηδενικά κάθε στήλης
    for (int j = 0; j < n; j++) {
        for (int i = 0; i < n; i++) {
            if (A[i * n + j] != 0) {
                m.col_ptr[j + 1]++;
            }
        }
    }
    // αθροίζουμε για να βρούμε πού ξεκινάει κάθε στήλη
    for (int j = 0; j < n; j++) {
        m.col_ptr[j + 1] += m.col_ptr[j];
    }
    m.nnz = m.col_ptr[n];
    alloc_values(&m);

    // γεμίζουμε τους πίνακες
    for (int j = 0; j < n; j++) {
        int pos = m.col_ptr[j];
        for (int i = 0; i < n; i++) {
            if (A[i * n + j] != 0) {
                m.values[pos] = A[i * n + j];
                m.rows[pos] = i;
                pos++;
            }
        }
    }
    return m;
}

static CSC build_parallel(const int *A, int n, int threads) {
    CSC m;
    m.col_ptr = calloc(n + 1, sizeof(int));
    if (m.col_ptr == NULL) {
        perror("calloc");
        exit(1);
    }

    // κάθε νήμα παίρνει δικές του στήλες
    #pragma omp parallel for num_threads(threads)
    for (int j = 0; j < n; j++) {
        for (int i = 0; i < n; i++) {
            if (A[i * n + j] != 0) {
                m.col_ptr[j + 1]++;
            }
        }
    }
    // κάθε βήμα χρειάζεται το προηγούμενο (άρα σειριακά)
    for (int j = 0; j < n; j++) {
        m.col_ptr[j + 1] += m.col_ptr[j];
    }
    m.nnz = m.col_ptr[n];
    alloc_values(&m);

    #pragma omp parallel for num_threads(threads)
    for (int j = 0; j < n; j++) {
        int pos = m.col_ptr[j];
        for (int i = 0; i < n; i++) {
            if (A[i * n + j] != 0) {
                m.values[pos] = A[i * n + j];
                m.rows[pos] = i;
                pos++;
            }
        }
    }
    return m;
}

// Στις 4 παρακάτω συναρτήσεις το x έχει την είσοδο και στο τέλος το αποτέλεσμα.
// Το y είναι βοηθητικό.

static void csc_serial(const CSC *m, u64 *x, u64 *y, int n, int iters) {
    for (int it = 0; it < iters; it++) {
        for (int i = 0; i < n; i++) {
            y[i] = 0;
        }
        for (int j = 0; j < n; j++) {
            for (int k = m->col_ptr[j]; k < m->col_ptr[j + 1]; k++) {
                y[m->rows[k]] += m->values[k] * x[j];
            }
        }
        memcpy(x, y, n * sizeof(u64));  // είσοδος της επόμενης επανάληψης
    }
}

static void csc_parallel(const CSC *m, u64 *x, u64 *y, int n, int iters, int threads) {
    for (int it = 0; it < iters; it++) {
        for (int i = 0; i < n; i++) {
            y[i] = 0;
        }
        // κάθε νήμα έχει δικό του y και στο τέλος αθροίζονται
        #pragma omp parallel for num_threads(threads) reduction(+:y[:n])
        for (int j = 0; j < n; j++) {
            for (int k = m->col_ptr[j]; k < m->col_ptr[j + 1]; k++) {
                y[m->rows[k]] += m->values[k] * x[j];
            }
        }
        memcpy(x, y, n * sizeof(u64));
    }
}

static void dense_serial(const int *A, u64 *x, u64 *y, int n, int iters) {
    for (int it = 0; it < iters; it++) {
        for (int i = 0; i < n; i++) {
            u64 sum = 0;
            for (int j = 0; j < n; j++) {
                sum += A[i * n + j] * x[j];
            }
            y[i] = sum;
        }
        memcpy(x, y, n * sizeof(u64));
    }
}

static void dense_parallel(const int *A, u64 *x, u64 *y, int n, int iters, int threads) {
    for (int it = 0; it < iters; it++) {
        // κάθε νήμα γράφει σε δικές του θέσεις του y
        #pragma omp parallel for num_threads(threads)
        for (int i = 0; i < n; i++) {
            u64 sum = 0;
            for (int j = 0; j < n; j++) {
                sum += A[i * n + j] * x[j];
            }
            y[i] = sum;
        }
        memcpy(x, y, n * sizeof(u64));
    }
}

int main(int argc, char *argv[]) {
    if (argc != 5) {
        printf("Usage: %s <n> <sparsity 0-100> <iterations> <threads>\n", argv[0]);
        return 1;
    }

    int n = atoi(argv[1]);
    int sparsity = atoi(argv[2]);
    int iters = atoi(argv[3]);
    int threads = atoi(argv[4]);

    if (n <= 0 || n > 40000 || sparsity < 0 || sparsity > 100 || iters <= 0 || threads <= 0) {
        printf("Invalid arguments\n");
        return 1;
    }

    int *A = malloc(sizeof(int) * n * n);
    u64 *x0 = malloc(sizeof(u64) * n);   // το αρχικό διάνυσμα
    u64 *y = malloc(sizeof(u64) * n);
    u64 *r1 = malloc(sizeof(u64) * n);   // ένα αποτέλεσμα για κάθε εκδοχή
    u64 *r2 = malloc(sizeof(u64) * n);
    u64 *r3 = malloc(sizeof(u64) * n);
    u64 *r4 = malloc(sizeof(u64) * n);
    if (A == NULL || x0 == NULL || y == NULL || r1 == NULL || r2 == NULL || r3 == NULL || r4 == NULL) {
        perror("malloc");
        return 1;
    }

    srand(1234);
    for (int i = 0; i < n * n; i++) {
        if (rand() % 100 < sparsity) {
            A[i] = 0;
        } else {
            A[i] = 1 + rand() % 10; // τα άλλα 1-10
        }
    }
    for (int i = 0; i < n; i++) {
        x0[i] = 1 + rand() % 10;
    }

    double start = omp_get_wtime();
    CSC m1 = build_serial(A, n);
    double t_build_serial = omp_get_wtime() - start;

    start = omp_get_wtime();
    CSC m2 = build_parallel(A, n, threads);
    double t_build_parallel = omp_get_wtime() - start;

    memcpy(r1, x0, n * sizeof(u64));
    start = omp_get_wtime();
    csc_serial(&m1, r1, y, n, iters);
    double t_csc_serial = omp_get_wtime() - start;

    memcpy(r2, x0, n * sizeof(u64));
    start = omp_get_wtime();
    csc_parallel(&m2, r2, y, n, iters, threads);
    double t_csc_parallel = omp_get_wtime() - start;

    memcpy(r3, x0, n * sizeof(u64));
    start = omp_get_wtime();
    dense_serial(A, r3, y, n, iters);
    double t_dense_serial = omp_get_wtime() - start;

    memcpy(r4, x0, n * sizeof(u64));
    start = omp_get_wtime();
    dense_parallel(A, r4, y, n, iters, threads);
    double t_dense_parallel = omp_get_wtime() - start;

    //όλες οι εκδοχές πρέπει να δίνουν το ίδιο αποτέλεσμα
    int ok = 1;
    for (int i = 0; i < n; i++) {
        if (r2[i] != r1[i] || r3[i] != r1[i] || r4[i] != r1[i]) {
            ok = 0;
        }
    }

    printf("build_serial %.6f\n", t_build_serial);
    printf("build_parallel %.6f\n", t_build_parallel);
    printf("csc_serial %.6f\n", t_csc_serial);
    printf("csc_parallel %.6f\n", t_csc_parallel);
    printf("dense_serial %.6f\n", t_dense_serial);
    printf("dense_parallel %.6f\n", t_dense_parallel);
    if (ok) {
        printf("Results match: YES\n");
    } else {
        printf("Results match: NO\n");
    }

    free(A);
    free(x0);
    free(y);
    free(r1);
    free(r2);
    free(r3);
    free(r4);
    free(m1.values);
    free(m1.rows);
    free(m1.col_ptr);
    free(m2.values);
    free(m2.rows);
    free(m2.col_ptr);
    return 0;
}
