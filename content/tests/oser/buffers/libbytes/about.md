Four files stand side by side: the library `libbytes.c`, its public header `libbytes.h`, and the two programs `pick.c` and `grep.c`. The tests call the library's functions, build it into `libbytes.a`, and link each program with that. This is what the header says:

```c
struct view { const char *start; size_t length; };   /* borrowed bytes */

struct array;                       /* only libbytes.c knows what is inside */

/* For elements of this size. NULL when there is no memory. */
struct array *array_new(size_t size);
/* Copies the element in. False when there is no memory. */
bool array_append(struct array *a, const void *element);
/* Copies the element out. False when nothing is there. */
bool array_get(const struct array *a, size_t at, void *element);
/* All elements in a row, good until the next append. */
const void *array_data(const struct array *a);
size_t array_length(const struct array *a);
/* Length 0. The memory is kept. */
void array_clear(struct array *a);
void array_free(struct array *a);

struct reader;
struct reader *reader_new(FILE *from);
/* 1: a line. 0: the end. -1: a failure. */
int reader_next(struct reader *r, struct view *line);
void reader_free(struct reader *r);

/* Clears the array, then adds a view for each field. */
bool split(struct view line, struct array *fields);
```

- An element that is appended lies outside the array. After an append that returns `false` the array is what it was before.
- Lines and fields are as in [the reader](02b.md) and [the splitter](02c.md): no line break, and empty fields count.
- A program cannot see into `struct array` and `struct reader`: `sizeof` of either does not compile outside the library.
- `./pick <number>` prints this field of every line, one to a line. The first field is number 1. A line that has no such field gives an empty line. When the number is not a positive whole number, `pick` prints nothing to standard output and ends with status 1.
- `./grep <text>` prints every line that contains the text, letter for letter.

Changing the order of the private fields and relinking, a shared library and CMake are for you: the tests do not look at them.
