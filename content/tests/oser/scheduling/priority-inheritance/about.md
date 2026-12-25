The tests run your program as `./inversion none` or `./inversion inherit`. It reads a task from each line: its name, its priority, its arrival, and for how many ticks it runs before it takes the lock, while it holds the lock, and afterwards. A larger number is a higher priority, and no two are equal. Who holds the lock for 0 ticks never takes it.

It prints a line for each thing that happens to the lock, and at the end who ran at each tick:

```console
$ printf 'L 1 0 0 3 1\nM 2 2 2 0 0\nH 3 1 0 1 0\n' | ./inversion inherit
0 L locks L=1/1 M=2/2 H=3/3
1 H waits L=1/3 M=2/2 H=3/3
3 L unlocks L=1/1 M=2/2 H=3/3
3 H wakes L=1/1 M=2/2 H=3/3
4 H unlocks L=1/1 M=2/2 H=3/3
L L L H M M L
```

A line has the tick, the task, what it does, and then the base and the effective priority of every task in the order of the input, also of those that have not arrived or are finished.

- At each tick the ready task with the highest effective priority runs, whether it holds the lock or not.
- A task takes the lock at the beginning of the first tick for which it needs it, when it is chosen to run. This costs no time. If another task holds the lock it waits, and the next best is chosen for the same tick.
- A task unlocks at the beginning of the tick after its last one with the lock, before anything else happens. The waiting task with the highest priority wakes and holds the lock from then on.
- With `inherit`, a task that holds the lock has the highest priority among its own and those of the tasks that wait. With `none` both numbers are always the same.

The first tick is 0. A tick in which nobody runs is a `-`, and no line ends with a blank.
