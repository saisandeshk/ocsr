Two files stand side by side: this one in C++ and `counter.c`, the program in C. The tests call three functions of the first:

```cpp
/* Each starts this many threads, records so many events in every one of
   them, and returns the total when all threads have ended. */
long count_locked(int threads, long events);   /* one counter, a mutex */
long count_atomic(int threads, long events);   /* one atomic counter */
long count_separate(int threads, long events); /* a counter per thread */
```

- The threads run at the same time: the last one is started before the first is waited for.
- Every call begins at 0.

`counter.c` is a program for POSIX threads and C17. It counts with one atomic counter and prints the total:

```console
$ ./counter 4 1000
4000
```

The tests also build both with ThreadSanitizer, where it is available, and expect no report. The addresses of the thread-local counters, the unsynchronized example and the measurements are for you.
