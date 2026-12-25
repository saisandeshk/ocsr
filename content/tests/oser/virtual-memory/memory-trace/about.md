The tests call these two functions, the plain version and the one with two independent partial sums:

```c
/* Adds up the bytes at these offsets. False when one of them is not
   inside the array: then *sum is as it was. */
bool sum_trace(const unsigned char *bytes, size_t size,
               const size_t *offsets, size_t n, uint64_t *sum);

bool sum_trace_split(const unsigned char *bytes, size_t size,
                     const size_t *offsets, size_t n, uint64_t *sum);
```

A byte counts from 0 to 255. An offset can occur more than once, and no offsets at all have the sum 0. Nothing outside the array is read, not even when an offset asks for it.

They also run your program. Its array holds the bytes 2, 5 and 8. It reads offsets from its standard input and prints their sum. When one is outside, it prints nothing there, says so on standard error and ends with status 1:

```console
$ echo '2 0 2' | ./trace
18
```

What you find in the disassembly is for you.
