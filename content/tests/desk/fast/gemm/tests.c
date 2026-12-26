#include "check.h"

void pack(int k, const float *b, int ldb, int width, float *strip);
void kernel(int k, const float *a, int lda, const float *strip, float *c, int ldc);
void gemm(int m, int n, int k, const float *a, const float *b, float *c);

enum { ROWS = 6, COLUMNS = 16 };

/* Small whole numbers, so that every sum is exact and the order of adding makes no difference. */
static void fill(float *x, long count, unsigned seed) {
    for (long i = 0; i < count; i++) seed = seed * 1103515245u + 12345u, x[i] = (float)(seed >> 16 & 7) - 3;
}

/* Room for floats that ends where a page ends. Whoever reads or writes one more is stopped at once. */
static float *at_the_edge(long count) {
    size_t page = 4096, bytes = (count * sizeof(float) + page - 1) / page * page;
    char *all = mmap(NULL, bytes + page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (all == MAP_FAILED || mprotect(all + bytes, page, PROT_NONE)) abort();
    return (float *)(all + bytes) - count;
}

/* One product, compared number by number with the definition. */
static void product(int m, int n, int k) {
    float *a = at_the_edge((long)m * k), *b = at_the_edge((long)k * n), *c = at_the_edge((long)m * n);
    fill(a, (long)m * k, m + 1), fill(b, (long)k * n, n + 2);
    for (long i = 0; i < (long)m * n; i++) c[i] = 1000; // what was in c before has no meaning
    gemm(m, n, k, a, b, c);
    for (int i = 0; i < m; i++)
        for (int j = 0; j < n; j++) {
            float want = 0;
            for (int p = 0; p < k; p++) want += a[i * k + p] * b[p * n + j];
            if (c[i * n + j] != want) {
                printf("%d x %d times %d x %d: row %d, column %d of c is wrong\n", m, k, k, n, i, j);
                CHECK_EQ(c[i * n + j], want);
            }
        }
    // The three are given back when the test ends.
}

TEST(pack_puts_sixteen_columns_side_by_side) {
    float b[3 * 20], strip[3 * COLUMNS];
    for (int i = 0; i < 3 * 20; i++) b[i] = i;
    pack(3, b + 2, 20, COLUMNS, strip);
    CHECK_EQ(strip[0], 2);
    CHECK_EQ(strip[15], 17);
    CHECK_EQ(strip[16], 22); // the second row of the strip begins right behind the first
    CHECK_EQ(strip[2 * COLUMNS + 15], 57);
}

TEST(pack_fills_a_narrow_strip_with_zeros) {
    float *b = at_the_edge(2 * 5), strip[2 * COLUMNS];
    for (int i = 0; i < 2 * 5; i++) b[i] = i + 1;
    for (int i = 0; i < 2 * COLUMNS; i++) strip[i] = 99;
    pack(2, b + 2, 5, 3, strip); // the last three columns of five
    CHECK_EQ(strip[0], 3);
    CHECK_EQ(strip[2], 5);
    CHECK_EQ(strip[3], 0);
    CHECK_EQ(strip[15], 0);
    CHECK_EQ(strip[16], 8);
    CHECK_EQ(strip[19], 0);
}

static float a[ROWS * 11], strip[9 * COLUMNS], c[ROWS * 20], before[ROWS * 20];

static void one_tile(void) {
    fill(a, ROWS * 11, 5), fill(strip, 9 * COLUMNS, 6), fill(c, ROWS * 20, 7);
    memcpy(before, c, sizeof c);
    kernel(9, a, 11, strip, c, 20);
}

TEST(kernel_multiplies_six_rows_by_a_strip) {
    one_tile();
    for (int i = 0; i < ROWS; i++)
        for (int j = 0; j < COLUMNS; j++) {
            float sum = 0;
            for (int p = 0; p < 9; p++) sum += a[i * 11 + p] * strip[p * COLUMNS + j];
            float got = c[i * 20 + j], added = got - before[i * 20 + j];
            if (added == sum) continue;
            printf("row %d, column %d of the tile\n", i, j);
            if (got == sum) printf("what was in c before is gone\n");
            CHECK_EQ(added, sum);
        }
}

TEST(kernel_leaves_the_numbers_beside_the_tile_alone) {
    one_tile();
    for (int i = 0; i < ROWS; i++) CHECK_MEM(c + i * 20 + COLUMNS, before + i * 20 + COLUMNS, 4 * sizeof(float));
}

TEST(gemm_multiplies_one_tile) { product(6, 16, 5); }
TEST(gemm_multiplies_many_tiles) { product(18, 64, 40); }
TEST(gemm_does_the_rows_that_are_left_over) { product(8, 16, 5); }
TEST(gemm_does_the_columns_that_are_left_over) { product(6, 21, 5); }
TEST(gemm_multiplies_a_row_by_a_column) { product(1, 1, 7); }

TEST(gemm_multiplies_every_small_size) {
    for (int m = 1; m <= 14; m++)
        for (int n = 1; n <= 34; n++) product(m, n, 1 + (m + n) % 4);
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

__attribute__((optimize("O3"), target("avx2,fma"))) static void loops(int m, int n, int k, const float *a, const float *b, float *c) {
    memset(c, 0, sizeof(float) * m * n);
    for (int i = 0; i < m; i++)
        for (int p = 0; p < k; p++)
            for (int j = 0; j < n; j++) c[i * n + j] += a[i * k + p] * b[p * n + j];
}

/* How many times as fast as the three loops. Both take turns, and the best of each counts. */
static double times_as_fast(int size) {
    size_t count = (size_t)size * size;
    float *a = malloc(count * sizeof *a), *b = malloc(count * sizeof *b), *c = malloc(count * sizeof *c);
    double best[2] = {1e9, 1e9};
    fill(a, count, 1), fill(b, count, 2);
    for (int turn = 0; turn < 24; turn++) {
        double begin = now();
        (turn % 2 ? gemm : loops)(size, size, size, a, b, c);
        double took = now() - begin;
        if (took < best[turn % 2]) best[turn % 2] = took;
        if (turn % 2 && turn > 4 && best[0] > 2.5 * best[1]) break;
    }
    printf("a product of size %d: %.1f ms with the three loops, %.1f ms with yours\n", size, best[0] * 1e3, best[1] * 1e3);
    return best[0] / best[1];
}

TEST_WITHIN(gemm_is_at_least_twice_as_fast_as_the_three_loops, 10) {
    double times = times_as_fast(480);
    CHECK(times >= 2);
}

TEST_WITHIN(gemm_is_as_fast_when_a_row_is_4096_bytes_long, 10) {
    double times = times_as_fast(1024);
    CHECK(times >= 2);
}
