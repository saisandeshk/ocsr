The tests call these three functions, and measure the last one:

```c
void pack(int k, const float *b, int ldb, int width, float *strip);
void kernel(int k, const float *a, int lda, const float *strip,
            float *c, int ldc);
void gemm(int m, int n, int k, const float *a, const float *b, float *c);
```

- A strip has `COLUMNS` floats in every row, also a narrow one. What `b` does not have is 0 in it.
- `kernel` adds to what is in `c`. It touches the 6 by 16 numbers of its tile and nothing beside them.
- `gemm` fills `c`. What was in it before has no meaning.
- `m`, `n` and `k` may be any number from 1 on, and behind the last number of a matrix there may be nothing at all.
- `gemm` has to be at least twice as fast as `plain`, for 480 by 480 and for 1024 by 1024. Every try is measured several times, and the best one counts.
