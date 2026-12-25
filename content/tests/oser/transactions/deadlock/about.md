Any language will do: the tests start the program and read what it prints. Its input has the counters, then the commands of the transactions, and in the last line whose turn it is:

```
$ cat crossed.txt
x=10 y=10
1 ADD x -3
1 ADD y 3
1 COMMIT
2 ADD y -4
2 ADD x 4
2 COMMIT
turns 1 2 1 2 1 1
$ ./deadlock < crossed.txt
x=10 y=10
1 ADD x -3 = 7
2 ADD y -4 = 6
1 waits for 2
2 waits for 1
2 ABORT
1 ADD y 3 = 13
1 COMMIT
x=7 y=13
```

- The trace has the lines of the [step before](rollback.md): the counters, what each turn did, and the counters at the end.
- A turn runs the next command of its transaction. If that is blocked, the next turn of the transaction tries it again.
- If a request has to wait and closes a cycle, `ABORT` of the victim follows at once, with no turn of its own. If there is still a cycle then, another one follows.
- The victim is the largest ID on the first cycle of a depth-first search that visits transactions and neighbors by increasing ID, as the exercise says.
- The turn of a transaction that has ended prints nothing.
- Every transaction ends with `COMMIT` or `ABORT`. Not all have to come that far within the given turns.

You need the code of the step before here. Copy it into this file, or keep it in a file beside this one and include it.
