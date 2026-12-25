The tests run your program as `./feedback <boost>`. It reads a task from each line: its name, its arrival, and how many ticks it runs, sleeps, runs and so on. It prints who runs at each tick, and then the two times of each task in the order of the input:

```console
$ printf 'C 0 8\nI 0 1 3 1\n' | ./feedback 100
C C I C C C I C C C
C response 0 turnaround 10
I response 2 turnaround 7
```

These rules leave one right answer for every input:

- A turn is two ticks, in one go or with sleeps between them. When a task has used its turn, it moves to the end of the lower queue and a new turn begins for it. In the lower queue the same goes on.
- Each tick goes to the first task of the upper queue, or to the first of the lower queue when the upper one is empty. A task stays where it is in its queue until its turn is over, it sleeps or it is finished.
- Each tick begins in this order:
  1. Tasks that arrive or wake join the end of their queue, in the order of the input. New ones begin in the upper queue.
  2. The task whose turn is over moves.
  3. At every multiple of `boost`, the lower queue moves to the end of the upper one in its order. Every task that has arrived, asleep or not, belongs to the upper queue then and begins a new turn.

The first tick is 0. A tick in which nobody runs is a `-`, and no line ends with a blank. A task that runs up to the end of tick 4 and sleeps for 2 ticks wakes at tick 7.
