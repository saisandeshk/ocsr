Without an argument the program prints one line, as in the table of the exercise. With one it runs until so many instructions have retired, or to the end if that comes first, and prints a report:

```console
$ echo '1007 4003 3403 2500 5410 4409 f000' | ./compare
7 10
$ echo '1007 4003 3403 2500 5410 4409 f000' | ./compare 100
halt
retired 7
cycles 10
stalls 1
discarded 0
```

- The reason is `halt`, `fault` or `limit`. A `HALT` that is the last instruction allowed is a `halt`. A fault does not count as retired.
- `discarded` counts only the fetches that a taken branch threw away.
- It returns 0 in all these cases.

The tests also give false reports to the function that compares:

```c
/* What the pipeline has in R. */
struct retired {
    enum status status; /* these types are the ones of your step.c */
    unsigned pc;
    uint16_t word;
    struct trace trace;
};

/* Runs one instruction on the sequential CPU.
   True when it is the one that the pipeline has retired. */
bool follow(struct machine *m, const uint16_t *program, size_t count,
            const struct retired *r);
```

- `trace.where` and `trace.value` mean nothing for `NO_EFFECT`. For a `FAULT` only the status and the PC mean something.
- What your program shows when the two CPUs differ is up to you. The tests cannot see it.

`step.c`, `decode.c` and `adder.c` of your [CPU](../cpu/README.md) become part of the program by themselves when you copy them into this folder.
