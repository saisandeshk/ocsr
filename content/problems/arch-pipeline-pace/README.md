---
name: arch-pipeline-pace
title: How much waiting room does a pipeline need? (bounded queues)
tags: [architecture, queueing, performance]
difficulty: Advanced
---

## Statement

Pictures go through three steps: check, make smaller, store. Each step has one worker, and between two steps there is a waiting room. If the room is full, the worker in front of it cannot get rid of its finished piece. It stands still, although it would have work. This is not an error. Without a limit, a slow step would let the queue in front of it grow until the memory is full. The question is how large the room has to be so that the standing still hardly costs anything.

Write `leave(times, room)`.

- `times[i][j]` is how long the step `j` works on the piece `i`. All pieces are there at the time 0 and are processed in their order.
- `room[j]` is the number of pieces that can wait between the steps `j` and `j + 1`. The place at the worker is not included. So with `room[j] = 0`, a worker hands over its piece directly, and only when the next one is free.

Return a list of lists of the same shape as `times`: the time at which the piece `i` *leaves* the step `j`. That is when it goes into the waiting room or to the next worker, or, in the last step, when it is finished.

### Example

The first list shows a slow step in the middle. After that, two steps have the same average speed, but the times vary.

```python
print(leave([[1, 3, 1]] * 4, room=[1, 1]))

rng = np.random.default_rng(0)
times = rng.exponential(1.0, (20_000, 2)).tolist()
for places in (0, 1, 5, 20, 20_000):
    end = leave(times, [places])[-1][-1]
    print(places, round(20_000 / end, 3))
```

```text output
[[1, 4, 5], [2, 7, 8], [4, 10, 11], [7, 13, 14]]
0 0.667
1 0.751
5 0.874
20 0.953
20000 0.989
```

In the first part, a piece is finished every 3 units, no matter how quick the others are. The fourth piece is done with the first step at 4 and can leave it only at 7. In the second part, both workers could finish one piece per unit of time. Without waiting room, they reach only two thirds of that.

### Rules

- There is at least one step. `room` has one entry less than there are steps.
- Times are not negative. Moving on takes no time.
- A piece leaves a step as soon as it is finished and there is a place for it. A place becomes free at the moment in which another piece leaves.
- With no pieces, the result is an empty list.
- 20,000 pieces with a few steps take a fraction of a second.

### Hints

<details>
<summary>Hint 1: when does the work on a piece begin?</summary>

Two things have to be true: the piece has left the step before, and the piece before it has left *this* step. If you know these two times, you know when it is finished.

</details>

<details>
<summary>Hint 2: when is there a place?</summary>

Behind the step $j$, there are `room[j]` places and the worker of the next step. If the piece $i$ is to go there, which earlier piece must have left the step $j + 1$ already?

</details>

## Theory

### Two thirds, three quarters, and so on

Take two steps with random times that follow an exponential distribution with the mean 1, and $k$ waiting places. The first step always has something to do. Count the pieces that have been finished by the first worker and not yet by the second one. There can be $0, 1, \dots, k + 2$ of them: one at the second worker, $k$ in the room, and one that the first worker cannot get rid of.

The number goes up when the first one finishes a piece, and down when the second one does. Both happen at the same rate. So in the long run, each of the $k + 3$ states occurs equally often. The second worker has nothing to do in exactly one of them, the state 0. So the pace is

$$
\frac{k + 2}{k + 3}
$$

Without a room, this is $\frac{2}{3}$, with one place $\frac{3}{4}$, with five $\frac{7}{8}$. The first places help a lot, and the hundredth hardly at all.

## Explanation

There are two different reasons for waiting. In the first part of the example, one step is slower *on average*. No waiting room helps against this. It only fills up. The only thing that helps is to make this step quicker or to give it a second worker. To make another step quicker does not bring anything at all.

In the second part, all are equally quick on average, and time is lost by chance alone: now the one has nothing to do, now the other one. A waiting room is the right remedy for this, since it keeps a slow piece from being noticed by the neighbors at once.

A room that is far too large does harm. If a step is slow on average, the queue in front of it is always full, and each piece spends most of its time waiting there. By [Little's law](cap-little), 10,000 waiting pieces at 100 per second mean 100 seconds. If this is a request of a user, they have long given up, and all work on it is for nothing.

A room of limited size passes the pressure to the front, from step to step, up to the source. There, somebody has to decide: wait, throw away, or say "no" to new customers. This is called *backpressure*. TCP does the same with its [window](net-tcp-receiver), and a shell pipeline such as `sort file | head` with a buffer of 64 kilobytes between the programs.

## Afterwards

<details>
<summary>What determines the pace of a pipeline whose steps always take the same time?</summary>

Only the slowest step. Waiting rooms and quicker neighbors change nothing.

</details>

<details>
<summary>What is a waiting room between two steps good for if both are equally quick on average?</summary>

It evens out the variations. Otherwise, each slow piece makes the neighbors stand still.

</details>

<details>
<summary>What happens with queues without a limit if one step is slower than the source?</summary>

The queue grows until the memory is full, and the waiting time grows with it. With a limit, the pressure reaches the source, which can react.

</details>
