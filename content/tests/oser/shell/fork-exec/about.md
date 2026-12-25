The tests run your program as `run <program> <argument>...`. The program they name uses the input and output that `run` itself was given. When it has ended, `run` prints one more line:

```
exit 3        it ended by itself, with status 3
signal 15     signal 15 ended it
```

- `run` itself ends with status 0 whenever the program could be started, however that program went.
- When it cannot be started, `run` prints nothing on standard output, names the program on standard error and ends with status 1.
- A name without a slash is looked up in `PATH`. A name with one is a path.
- The program finds the descriptors 0, 1 and 2 open, and none that `run` opened for itself.

No program in the tests ends with 126 or 127 by itself.

Drawing the two processes and checking which PID stays the same is for you: the tests do not look at it.
