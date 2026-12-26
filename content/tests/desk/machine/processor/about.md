The tests give bytes to this function, and compare what it returns:

```c
/* True when the function came to its ret: then *result is rax. False when
   there was an instruction that this processor does not know. */
bool run(const uint8_t *code, size_t size, int64_t a, int64_t b,
         int64_t *result);
```

- `a` arrives in `rdi` and `b` in `rsi`, as in every C function on Linux. That line is there already.
- `add`, `sub`, `cmp` and `test` set the flags. `mov` and the jumps leave them as they are. After an `imul` nobody asks for them.
- What is not in the table gets the answer false. That holds for `48 89 37` as well: its last byte begins with the bits `00`, and then it names a place in memory and not a register.
- Every function in the tests comes to an end when its jumps are right.
- What your program prints is up to you. A test that fails shows it.
