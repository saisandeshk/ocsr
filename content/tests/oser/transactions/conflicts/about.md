Any language will do: the tests start the program and read what it prints. Without an argument it reads one line and prints `acyclic` or `cycle`, as the exercise says. With the argument `explain` it reads the same line and prints what it found instead:

```
$ echo 'R1(x) W2(x) R3(y)' | ./conflicts explain
1 2 x
order 1 2 3
$ echo 'R1(x) W2(x) R2(y) W1(y)' | ./conflicts explain
1 2 x
2 1 y
cycle 1 x 2 y 1
```

- First the edges, one on a line: from, to, and the key. Two operations or ten on the same key, an edge is printed once. The order of these lines is up to you.
- Then, if the graph has no cycle, `order` with every transaction of the history once, so that each edge goes from left to right. If there are several such orders, print any.
- Otherwise `cycle`, a way along the edges back to where it began, with the key of the edge between two transactions. Only the first transaction is named twice. If there are several cycles, print any.
