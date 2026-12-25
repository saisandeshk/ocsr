The tests call these functions:

```c
enum op { NOP, LDI, ADD, LD, ST, JZ, HALT };
struct instruction {
    enum op op;
    unsigned x, y, n; /* as in the machine contract */
};

/* False when the word is no instruction. */
bool decode(uint16_t word, struct instruction *to);

/* The word of an instruction that exists. */
uint16_t encode(struct instruction i);
```

What `decode` leaves in a field that the operation does not have is up to you, as long as your `encode` can take it.

Later steps use this file too, so keep `main` in another one.
