The tests call these functions:

```c
/* size bytes that begin at a multiple of alignment.
   NULL when that cannot be done. */
void *aligned_malloc(size_t size, size_t alignment);

/* Releases what aligned_malloc returned. */
void aligned_free(void *ptr);
```

- An alignment is valid when it is a power of two and at least that of a pointer, which is 8 here. Any other gives `NULL`.
- Every one of the `size` bytes can be written, and writing them does no harm to what `aligned_free` needs.
- A request that fails leaves nothing behind.

The tests never ask for 0 bytes and never release `NULL`. A `main` for trying things out is welcome. They do not run it.
