The tests call this function:

```c
/* Runs argv[0] with its input from one file and its output to another, and
   waits for it. argv ends with NULL. Returns the status it ended with, or -1
   with the reason in errno when a file could not be opened. */
int redirect(const char *input, const char *output, char **argv);
```

- The output file is made if it does not exist, and emptied if it does.
- The input is opened first. When that fails, the output file is not touched.
- When a file cannot be opened, `redirect` names it on standard error and does not start the program.
- When the program cannot be started, the status is 127, as in every shell. When a signal ended it, 128 and the number of the signal.
- Your own descriptors are afterwards what they were before, whatever went wrong. Descriptor 0 or 1 may be closed when `redirect` is called.
- `errno` still holds the reason after everything is cleaned up. The tests have a `close` that changes `errno`, as any call may.

They also run your program, as `redirect <input> <output> <program> <argument>...`. It prints nothing of its own on standard output. It ends with the status of the program, or with 1 when a file could not be opened.
