The tests call this function, the version with two moving positions:

```c
/* The first of the spans of this width that hold the most delimiters:
   where it starts and how many it holds. False when there is no span:
   the line is shorter than the width, or the width is zero. */
bool span(const char *line, size_t length, size_t width, char delimiter,
          size_t *start, size_t *count);
```

- The line is given without its line break, and nothing has to follow it in memory. It is not changed.
- A line of two million bytes with a width of one million has to be done within two seconds. Rescanning every span takes far longer.
- `span` takes no memory of its own.

They also run your program as `./span <width> <delimiter>`. For every line of its standard input it prints the start and the count with one blank between them, or `-` when the line is shorter than the width:

```console
$ printf 'a,,b,c\na\n,,,\n' | ./span 3 ,
0 2
-
0 3
```

When the width is not a positive whole number, it says so on standard error, prints nothing else and ends with status 1.

The program reads its lines with [your line reader](02b.md). It can stand in the same file, or in a file of its own beside it.

The baseline and the two counts of inspected bytes are for you: the tests do not look at them.
