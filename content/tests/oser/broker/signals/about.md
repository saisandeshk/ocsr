The tests start the worker with a file that holds its interval in milliseconds, send it signals, and read what it prints:

```
$ echo 500 > interval.txt
$ ./worker interval.txt
interval 500
status 1
status 2
interval 100      after a change of the file and a SIGHUP
status 3
status 4
stopped           after a SIGTERM
```

- Each line is out as soon as it is printed, also when the output is a pipe.
- The first `status` comes one interval after the start, and then one after each further interval. The numbers go on after a reload.
- After `SIGHUP` the worker reads the file and prints the `interval` that holds from now on. The next `status` comes one interval after that. It does not wait for the end of the old one.
- When the file is gone at a reload, or holds no whole number from 1 to 1,000,000, the old interval stays. The worker says so on standard error and still prints `interval` with the old number. At the start that is an error, and the worker ends with status 1.
- After `SIGTERM` it prints `stopped` and ends with status 0, without waiting for the end of the interval.
- A signal can arrive at any moment, also right before the worker begins to wait.
- Several signals that arrive together can lead to one reload.

What a handler may do is something that the tests cannot see. Go through yours with the list in [signal-safety(7)](https://man7.org/linux/man-pages/man7/signal-safety.7.html).
