The tests make modules of the kind that `assemble` makes and call one function:

```c
struct image {
    uint16_t words[MAX_WORDS];
    size_t count;
};

/* Puts the modules one behind the other. False when they do not fit
   together. Then the image stays as it was. */
bool link_modules(const struct module *modules, size_t count,
                  struct image *to);
```

- `struct module` is the one of the step before.
- The definitions and patches of a module can come in any order.
- There can be more than one mistake in the modules. Which one you find first does not matter.

The last step uses this file too, so keep `main` in another one.
