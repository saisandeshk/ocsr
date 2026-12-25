The tests call these functions:

```c
/* One column: its sum bit and the carry for the next column. */
void full_add(bool a, bool b, bool carry_in, bool *sum, bool *carry_out);

/* Sixteen columns, from the lowest bit to the highest. */
uint16_t add16(uint16_t a, uint16_t b, bool carry_in, bool *carry_out);

/* The sum of a and b, or b itself when copy_b is set. */
uint16_t alu(uint16_t a, uint16_t b, bool copy_b);
```

They cannot see how `add16` gets its result. That it is built from sixteen columns is up to you.

The later steps can use this file too, so keep `main` in another one.
