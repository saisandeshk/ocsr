With [the definitions of the first step](handles.md) the tests call this function:

```c
enum { MAX_ROOTS = 64 };
struct runtime {
    struct heap heap;
    struct value roots[MAX_ROOTS]; /* the first depth ones protect pairs */
    size_t depth;
};

/* What to build: a number, or a pair of two parts. */
struct tree {
    const struct tree *left, *right; /* both NULL in a number */
    int64_t number;
};

/* Builds the left part, then the right one, then the pair around them.
   *made is the result. False when the heap or the root stack is full. */
bool build(struct runtime *r, const struct tree *t, struct value *made);
```

- Before each new pair there is a collection, also when slots are free.
- The root stack is as it was when `build` returns, whether it was true or false. So nothing protects `made` any more: that is up to the caller.
- A root stack of 64 is enough for every tree of the tests, except where they fill it.

`reclaim.c`, `mark.c` and `handles.c` in the same folder become part of the program by themselves.
