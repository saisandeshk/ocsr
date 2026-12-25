The tests build their own graphs from [the definitions of the first step](handles.md) and call this function:

```c
/* Sets the mark of each pair that can be reached from the roots, and of
   no other. *found is how many pairs that are. False when it comes to a
   reference that is not valid. */
bool mark(struct heap *h, const struct value *roots, size_t count,
          size_t *found);
```

- No pair is marked when it is called.
- A root can be any value, also nil or a number, and can come more than once.
- Apart from the marks the heap stays as it is.
- After it has returned false, `found` and the marks do not matter.

`handles.c` in the same folder becomes part of the program by itself. Later steps use this file too, so keep `main` in another one.
