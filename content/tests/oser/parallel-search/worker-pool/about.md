The tests run your program. `-j` and the number of workers may stand in front, from 1 to 64. Without it the number is up to you:

```console
$ ./pfind -j 2 oak a.txt b.txt
a.txt:1
a.txt:3
total 2
pfind: b.txt: No such file or directory
```

- For each line that contains the text, letter for letter, it prints the path as it was given, a colon and the number of the line, counted from 1. These lines can come in any order. A file that is named twice is searched twice.
- The last line on standard output is `total` and the number of lines that were printed before it.
- A file that cannot be opened or read is a message with its path on standard error. All others are searched as usual, and the status is 1 at the end. Otherwise it is 0, also when nothing was found.
- That many workers search at the same time. The threads that hand out the paths and print come on top.
- Paths and matches wait in queues of a fixed size. The memory does not grow with the number of matches, even when nobody reads the output for a while.

The tests also build this file with ThreadSanitizer, where it is available, and expect no report. Measuring the throughput, and other matchers, are for you.
