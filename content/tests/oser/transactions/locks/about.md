Any language will do: the tests start the program and read what it prints. It reads one request on each line, until its input ends. A key is a lowercase letter.

```
1 SHARED x         transaction 1 asks for a shared lock on x
1 EXCLUSIVE x      it asks for an exclusive lock
1 RELEASE          it gives back everything it holds
```

For each `SHARED` and `EXCLUSIVE` it prints one line, `1 holds x`, or who is in the way, by increasing ID: `3 waits for 1 2`. `RELEASE` prints nothing.

```
$ printf '1 SHARED x\n2 SHARED x\n3 EXCLUSIVE x\n' | ./locks
1 holds x
2 holds x
3 waits for 1 2
```

A request that has to wait is not remembered: if the transaction still wants the lock, the same line comes again later.

The next steps of the project need this table of locks, so keep it apart from the reading and printing.
