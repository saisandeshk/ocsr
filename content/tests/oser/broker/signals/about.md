The tests start your worker as `signals <file>`. The file holds one number: how many milliseconds lie between two lines of status, from 1 to 1,000,000.

```console
$ echo 500 > interval.txt
$ ./signals interval.txt
interval 500
working
working
```

- It begins with `interval` and the number. Then `working` comes each time the interval has passed. Each line leaves the program at once, also when the output is a pipe.
- After `SIGHUP` it reads the file again and prints the `interval` line anew. From then on the new number counts: it does not wait until the old interval has passed.
- When the file is missing or does not hold such a number, the worker says so on standard error and goes on with the interval it has. At the start it has none, and ends with status 1.
- After `SIGTERM` it prints `stopped` as its last line and ends with status 0. This too does not wait for the interval.
- When several `SIGHUP` come close together, one reload after the last of them is enough.

In one test a signal comes at the worst moment: right before the call in which your program waits.

Whether everything you call in a handler is safe there, no test can tell for sure. That is for you to look up.
