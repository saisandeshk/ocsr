The tests use your event heap by itself:

```cpp
struct event {
    int time;
    int id;
};

class event_heap {
public:
    bool empty() const;
    void add(event e);
    event take(); // the earliest. Of several, the one added first
};
```

With 200,000 events it is done within a second or two. A linear scan for each `take` needs far longer. `take` is never called on an empty heap.

They also run your program, as `./schedule fcfs` for first come, first served, or as `./schedule rr <ticks>` for round robin with turns of that length. It reads a task from each line: name, arrival and burst. It prints who runs at each tick, and then the two times of each task in the order of the input:

```console
$ printf 'A 0 3\nB 0 2\n' | ./schedule rr 1
A B A B A
A response 0 turnaround 5
B response 1 turnaround 4
```

- The first tick is 0. A tick in which nobody runs is a `-`. There is one blank between two ticks and none at the end.
- Tasks that arrive at the same tick join the queue in the order of the input.
- A task that arrives just as a turn ends joins the queue before the task that had the turn.
