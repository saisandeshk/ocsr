The tests call these functions. What is inside a `struct bytes` is up to you: they only hold a pointer to one.

```c
struct bytes;

struct bytes *bytes_new(void);                             /* empty; NULL when there is no memory for it */
bool   bytes_append(struct bytes *b, unsigned char byte);  /* false when there is no memory to grow */
bool   bytes_get(const struct bytes *b, size_t at,         /* false when nothing is stored at this position */
                 unsigned char *byte);
size_t bytes_length(const struct bytes *b);                /* how many bytes are stored */
size_t bytes_capacity(const struct bytes *b);              /* how many fit before it must grow */
void   bytes_free(struct bytes *b);
```

- The first four bytes fit without growing. The fifth makes it grow.
- After an append that returns `false`, the array is what it was before: the same bytes, length and capacity.
- The capacity is to double, or grow by another fixed factor. Growing by one at a time fails a test.
- `bytes_free` releases everything the array has taken.

They also run your program. It reads its whole standard input and prints the same bytes in reverse order, and nothing else. A line break and a zero byte are bytes like any other.

Comparing the two ways to grow, and working with the sanitizers, is for you: the tests do not look at it.
