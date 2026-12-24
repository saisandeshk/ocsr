The tests call this function:

```c
struct view {
    const char *start;
    size_t length;
};

/* The fields of a line: an array of *count views that the caller frees.
   NULL when there is no memory. */
struct view *split(const char *line, size_t length, size_t *count);
```

- The line is given without its line break, and nothing has to follow it in memory. Fields are separated by commas.
- A view points into the line. The line itself is neither copied nor changed.
- There is always one field more than there are commas, so an empty line has one empty field.
- When there is no memory for all of the views, nothing is left behind.

They also run your program. It reads one line from its standard input and prints the length of each field, with one blank between two numbers and a line break at the end.

Advancing a copy of a view and explaining what `const` protects is for you: the tests do not look at it.
