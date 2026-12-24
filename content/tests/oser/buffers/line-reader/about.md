The tests call these functions. What is inside a `struct reader` is up to you: they only hold a pointer to one.

```c
struct reader;

struct reader *reader_new(FILE *from);     /* reads this stream; NULL when there is no memory */
int  reader_next(struct reader *r,         /* 1: a line. 0: the end. -1: reading failed, or no memory */
                 const char **line, size_t *length);
void reader_free(struct reader *r);        /* the stream stays open: closing it is for the caller */
```

- After `1`, `*line` and `*length` say where the line is and how long, **without** its line break. Nothing has to follow it in memory, and it is good until the next call.
- After `-1` they say what was read of the line so far.
- At the end, every further call returns `0` again.
- A zero byte is a byte like any other.
- Once the buffer has grown it is used again: a later line that fits takes no new memory.

They also run your program. It reads its standard input and prints each line as its number, a blank and the line. Every line it prints ends with a line break, the last one too. After the number of an empty line the blank may be there or not.
