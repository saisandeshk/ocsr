// gemm.c: a matrix product that keeps a core busy.
//
// c = a × b: a has m rows and k columns, b has k rows and n columns, so c has m rows and n columns.
// Every matrix lies in memory row after row, so row 1 begins right behind the end of row 0.

#pragma GCC optimize("O3")     // a program is built without optimizing here, unless it asks for it
#pragma GCC target("avx2,fma") // vectors of eight floats, and multiply and add as one instruction

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { ROWS = 6, COLUMNS = 16 }; // the size of a tile of c

/* The three loops in their best order. This is what your product has to beat. */
static void plain(int m, int n, int k, const float *a, const float *b, float *c) {
    memset(c, 0, sizeof(float) * m * n);
    for (int i = 0; i < m; i++)
        for (int p = 0; p < k; p++)
            for (int j = 0; j < n; j++) c[i * n + j] += a[i * k + p] * b[p * n + j];
}

/* Copies a strip of b, so that its numbers lie side by side: k rows of COLUMNS floats, without a gap.
 * b points to the first number of the strip, and a row of b is ldb floats long. At the right end of the
 * matrix there may be fewer columns left than a strip has. Then `width` says how many, and the rest of
 * each row in the strip is 0. */
void pack(int k, const float *b, int ldb, int width, float *strip) {
    for (int p = 0; p < k; p++)
        for (int j = 0; j < COLUMNS; j++) strip[p * COLUMNS + j] = j < width ? b[p * ldb + j] : 0;
}

/* Adds to a tile of c, ROWS by COLUMNS, what ROWS rows of a times a strip give. A row of a is lda
 * floats long, a row of c is ldc floats long. */
void kernel(int k, const float *a, int lda, const float *strip, float *c, int ldc) {
    float tile[ROWS][COLUMNS] = {0}; // small enough that gcc keeps it in twelve registers
    for (int p = 0; p < k; p++)
        for (int i = 0; i < ROWS; i++)
            for (int j = 0; j < COLUMNS; j++) tile[i][j] += a[i * lda + p] * strip[p * COLUMNS + j];
    for (int i = 0; i < ROWS; i++)
        for (int j = 0; j < COLUMNS; j++) c[i * ldc + j] += tile[i][j];
}

/* The same tile, with the strip where it lies in b. */
static void unpacked(int k, const float *a, int lda, const float *b, int ldb, float *c, int ldc) {
    float tile[ROWS][COLUMNS] = {0};
    for (int p = 0; p < k; p++)
        for (int i = 0; i < ROWS; i++)
            for (int j = 0; j < COLUMNS; j++) tile[i][j] += a[i * lda + p] * b[p * ldb + j];
    for (int i = 0; i < ROWS; i++)
        for (int j = 0; j < COLUMNS; j++) c[i * ldc + j] += tile[i][j];
}

/* c = a × b, for matrices of any size. */
void gemm(int m, int n, int k, const float *a, const float *b, float *c) {
    float *strip = aligned_alloc(64, sizeof(float) * COLUMNS * k);
    int whole = m - m % ROWS;
    memset(c, 0, sizeof(float) * m * n);
    for (int j = 0; j < n; j += COLUMNS) {
        int width = n - j < COLUMNS ? n - j : COLUMNS;
        pack(k, b + j, n, width, strip);
        for (int i = 0; i < whole; i += ROWS) {
            if (width == COLUMNS) {
                unpacked(k, a + i * k, k, b + j, n, c + i * n + j, n);
            } else {
                // The tile would reach over the edge of c: work in one of your own, and take what belongs to c.
                float tile[ROWS * COLUMNS] = {0};
                kernel(k, a + i * k, k, strip, tile, COLUMNS);
                for (int r = 0; r < ROWS; r++) memcpy(c + (i + r) * n + j, tile + r * COLUMNS, sizeof(float) * width);
            }
        }
    }
    free(strip);
    plain(m - whole, n, k, a + whole * k, b, c + whole * n); // fewer rows than a tile has
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

typedef void Product(int m, int n, int k, const float *a, const float *b, float *c);

/* How many billion additions and multiplications are done in a second: the best of a few tries. */
static double speed(Product *product, int size, const float *a, const float *b, float *c) {
    double work = 2.0 * size * size * size, best = 0;
    for (int tries = size < 200 ? 2000 : 4; tries > 0; tries--) {
        double begin = now();
        product(size, size, size, a, b, c);
        double got = work / (now() - begin) * 1e-9;
        if (got > best) best = got;
    }
    return best;
}

int main(void) {
    int sizes[] = {96, 480, 1000, 1024};
    printf("%6s %15s %15s\n", "size", "three loops", "yours");
    for (int s = 0; s < 4; s++) {
        int size = sizes[s];
        size_t bytes = sizeof(float) * size * size;
        float *a = malloc(bytes), *b = malloc(bytes), *c = malloc(bytes), *right = malloc(bytes);
        for (int i = 0; i < size * size; i++) a[i] = rand() % 9 - 4, b[i] = rand() % 9 - 4;
        double loops = speed(plain, size, a, b, right), yours = speed(gemm, size, a, b, c);
        printf("%6d %8.0f GFLOP/s %8.0f GFLOP/s%s\n", size, loops, yours,
               memcmp(c, right, bytes) ? "   but the numbers are wrong" : "");
        free(a), free(b), free(c), free(right);
    }
}
