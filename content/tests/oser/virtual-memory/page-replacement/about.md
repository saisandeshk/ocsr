The tests run your program as `./replace fifo` or `./replace clock`. It reads page numbers from its standard input. For each page that takes the place of another it prints a line, and at the end how many accesses missed, those that filled an empty frame included:

```console
$ echo '1 2 3 4 2 5' | ./replace clock
4 replaces 1
5 replaces 3
misses 5
```

There are three frames, filled in order. The rules for the clock are those of the exercise: the hand starts at the first frame, a page is marked when it is loaded and whenever it is read, and the hand moves only when it looks for a page to replace. It passes the frame that it has just replaced.

How you separate the policies from the simulator is for you. The tests do not look at it.
