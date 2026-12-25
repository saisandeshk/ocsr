The tests call this function:

```c
struct machine {
    uint16_t r[4];
    unsigned pc;
    uint16_t data[256];
};
enum status { PROGRESS, HALTED, FAULT };
enum effect { NO_EFFECT, REGISTER, MEMORY, BRANCH };
struct trace {
    enum effect effect;
    unsigned where; /* the register, the data word, or the next PC */
    uint16_t value; /* what was written, or 1 for a branch taken */
};

/* Runs the instruction at the PC. The program has count words. */
enum status step(struct machine *m, const uint16_t *program,
                 size_t count, struct trace *t);
```

- `LDI`, `ADD` and `LD` have the effect `REGISTER`, `ST` has `MEMORY`, `JZ` has `BRANCH` whether it jumps or not, and `NOP` and `HALT` have `NO_EFFECT`.
- `where` and `value` do not matter for `NO_EFFECT`, and nothing in the trace matters after a `FAULT`.

`decode.c` and `adder.c` in the same folder become part of the program by themselves. The last step uses this file too, so keep `main` in another one.
