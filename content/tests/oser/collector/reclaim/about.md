The tests build their own graphs from [the definitions of the first step](handles.md) and call this function:

```c
struct collected {
    size_t live, reclaimed, free; /* slots */
};

/* Frees every pair that cannot be reached from the roots. False when it
   comes to a reference that is not valid: then nothing is freed. */
bool collect(struct heap *h, const struct value *roots, size_t count,
             struct collected *result);
```

- No pair is marked when it is called, and none when it returns, whether it was true or false.
- `free` counts all slots that are free afterwards, `reclaimed` only the new ones among them.
- Pairs that stay keep their slot, their generation and both values.

`mark.c` and `handles.c` in the same folder become part of the program by themselves. Later steps use this file too, so keep `main` in another one.
