Any language will do: the tests start the program and read what it prints. Without an argument it runs transactions, with the argument `verify` it judges a trace.

**Running.** The input and the trace are those of the [step before](deadlock.md), with one difference: the line `turns` may be missing. Then the turns go round, by increasing ID, among the transactions that have not ended, until all have.

```
$ cat ordered.txt
x=10 y=10
1 ADD x -3
1 ADD y 3
1 COMMIT
2 ADD x 4
2 ADD y -4
2 COMMIT
$ ./transfer < ordered.txt
x=10 y=10
1 ADD x -3 = 7
2 waits for 1
1 ADD y 3 = 13
2 waits for 1
1 COMMIT
2 ADD x 4 = 11
2 ADD y -4 = 9
2 COMMIT
x=11 y=9
```

If there is a line `turns` and it ends too early, each transaction that has not ended is reported with the command it is at, by increasing ID, before the last line: `left 2 ADD x 4`.

**Verifying.** `./transfer verify` reads such a trace, which may come from a scheduler with a mistake. It runs the committed transactions again, one after another, in an order that follows from their conflicts, and prints one line:

- `order 1 2`: they ran in this order, and each `READ` and `ADD` had the value of the trace, and so did the counters at the end. The program ends with status 0.
- `cycle`: the conflicts allow no order. Status 1.
- `differs`: there is an order, but a value of a committed transaction or a counter at the end is another one. Status 1.

You need the code of the steps before here: the scheduler, and the [conflict graph](conflicts.md). Copy it into this file, or keep it in files beside this one and include them.
