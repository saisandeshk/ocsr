Any language will do: the tests start the program and read what it prints. The first line of its input has the counters, in alphabetical order. Each line after it is an attempt to run one command:

```
$ cat undo.txt
x=10 y=4
1 ADD x -3
1 ADD x -2
2 READ x
1 ABORT
2 READ x
$ ./rollback < undo.txt
x=10 y=4
1 ADD x -3 = 7
1 ADD x -2 = 5
2 waits for 1
1 ABORT
2 READ x = 10
x=10 y=4
```

- It prints the counters, a line for each attempt, and at the end the counters as they are then.
- An accepted `READ` or `ADD` is repeated with the value that the counter has now. A blocked one names those in the way by increasing ID, as in the [table of locks](locks.md), and changes nothing. Whoever wants to retry it writes the line again.
- Counters are signed and have 64 bits. An `ADD` whose sum does not fit aborts its transaction: instead of the `ADD`, the line says `1 ABORT`.
- Once a transaction has ended, further lines with its ID do nothing and print nothing.

You need your table of locks here. Copy its code into this file, or keep it in a file beside this one and include it.
