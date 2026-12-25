The tests call this function with programs of their own:

```c
/* Runs two programs at the same time, the output of the first being the
   input of the second. Both arrays end with NULL. Returns when both have
   ended, with the status of the second. */
int run_pipe(char **first, char **second);
```

- The first program reads your own input, and the second writes to your own output.
- When one of them cannot be started, its status is 127 and the other still runs: a second program without a first reads the end of the input at once.
- When a signal ended the second program, the status is 128 and the number of the signal.
- Each program finds the descriptors 0, 1 and 2 open, and no end of the pipe besides.
- Afterwards you hold no descriptor and no child that you did not hold before.

They also run your program, `runpipe` without arguments. It connects `printf 'one two\n'` to `wc -w`, so it prints `2`.

The table of who holds which end is for you: the tests do not look at it.
