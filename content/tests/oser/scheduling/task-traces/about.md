The tests run your program as `./schedsim rr <ticks> <file>` or `./schedsim feedback <boost> <file>`. The file has a task on each line, written as for [the feedback queues](10b.md): name, arrival, and how many ticks it runs, sleeps, runs and so on.

```console
$ cat tasks.txt
A 2 1 3 1
B 9 2
$ ./schedsim rr 2 tasks.txt
- - A - - - A - - B B
A waited 0 finished 7
B waited 0 finished 11
running 4 idle 7
```

The first line shows who runs at each tick. A task waits in every tick in which it could run and another one does. It is finished at the end of its last tick, so a task whose last tick is 6 finishes at 7. The last line counts the ticks.

- The feedback queues follow the rules of [that step](10b.md), with turns of two ticks.
- In round robin, tasks that arrive or wake join the queue in the order of the file. The task whose turn ends at that tick joins after them. Nobody is interrupted during a turn, and a task that wakes begins a new one.

The lock and the comparison with your measurements are not tested.
