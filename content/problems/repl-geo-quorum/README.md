---
name: repl-geo-quorum
title: Where to put the copies? (a majority around the world)
tags: [databases, distributed-systems, replication]
difficulty: Intermediate
---

## Statement

A database keeps every row in several regions of the world, so that a region can burn down without a loss. One of the copies is the *leader*. All writes go to it, it sends them to the others, and a write counts as soon as a *majority* of all copies has it, the leader included. The minority may be slow or far away without anybody noticing.

So the places matter a lot. With the wrong three regions, every click in the shop takes a fifth of a second longer. And a choice that is quick on a normal day can be slow on the day when a region is gone.

`rtt[a][b]` is the time in milliseconds for a message from region `a` to region `b` and back. It is symmetric, and `rtt[a][a]` is the small time within a region. `users` is a dictionary from region to the number of writes that come from there.

Write three functions.

- `commit_time(rtt, leader, copies, lost=())` returns how long the leader waits until a majority has the write. The leader itself has it at once, at time 0. `copies` contains the leader. The regions in `lost` do not answer, but they still belong to the copies when the majority is counted. If it cannot be reached, the time is infinite.
- `write_time(rtt, users, leader, copies, lost=())` returns the mean time of a write as the users see it: to the leader and back, plus the time for the majority.
- `best(rtt, users, copies, lost=())` returns the pair of the best leader and its mean time. A region in `lost` cannot lead. If there is no majority any more, it returns `None`.

### Example

Three quarters of the writes come from the east of the USA. The times are rounded, of the size that one measures between such places.

```python
regions = "east", "ohio", "west", "ireland", "tokyo"
table = [
    [1, 12, 65, 70, 150],
    [12, 1, 50, 80, 140],
    [65, 50, 1, 130, 100],
    [70, 80, 130, 1, 200],
    [150, 140, 100, 200, 1],
]
rtt = {a: dict(zip(regions, row)) for a, row in zip(regions, table)}
users = {"east": 75, "west": 10, "ireland": 15}

for copies in combinations(regions, 3):
    worst = max(best(rtt, users, copies, [r])[1] for r in copies)
    leader, time = best(rtt, users, copies)
    print(f"{leader:8}{time:6.1f}{worst:7.1f}  {' '.join(copies)}")
```

```text output
east      29.8   82.8  east ohio west
east      29.8  106.0  east ohio ireland
east      29.8  167.8  east ohio tokyo
east      82.8  195.7  east west ireland
east      82.8  168.3  east west tokyo
east      87.8  265.6  east ireland tokyo
ohio      76.0  195.7  ohio west ireland
ohio      76.0  168.3  ohio west tokyo
ohio     106.0  265.6  ohio ireland tokyo
west     168.3  265.6  west ireland tokyo
```

The second column is the normal day, the third one the worst day on which one region is missing. The first three choices are equally quick on a normal day, and on the bad day one of them is twice as slow as another.

### Rules

- A majority of $n$ copies is $\lfloor n/2 \rfloor + 1$. Four copies need three.
- The answers of the copies come independently of each other. The leader asks all of them at once.
- With equal times, the leader that comes first in `copies` is chosen.
- `lost` may contain regions that hold no copy. The users in a lost region go on writing, from another place at the same distance, so `users` stays as it is.
- `users` contains at least one write.

### Hints

<details>
<summary>Hint 1: who makes the majority complete?</summary>

Sort the answers by time. The leader is the first one, with 0. Which place in this list decides?

</details>

<details>
<summary>Hint 2: lost regions</summary>

An answer that never comes can be written as `float("inf")`. How does the time for the majority look if too many are lost?

</details>

## Theory

### Why a majority

Two majorities of the same $n$ copies always have one copy in common, since together they are more than $n$. So whoever asks a majority later finds at least one copy that has the write. With $n = 2f + 1$ copies, $f$ can be missing.

An even number brings nothing. Four copies need three answers, and so one can be missing, as with three copies. The fourth one costs money, and the majority is one answer further away.

### What decides about the time

The time for the majority is the time of the $\lfloor n/2 \rfloor$-th nearest other copy. With three copies it is the *nearest* one, with five the second nearest. The far ones do not count. That is why one often sees two copies close to each other and a third one far away. It costs nothing on a normal day, and it protects against the loss of one of the near ones.

## Explanation

People often think that a copy in Tokyo makes each write as slow as Tokyo. The table shows that this is not so: with `east` and `ohio` next to each other, the third place hardly matters. It matters when one of the two is gone. Then the third one becomes part of *every* majority, and each write waits for it. A test that measures only on good days will not find this.

The leader is chosen here so that the mean is smallest. This is not always the place with the most users. If they are spread over the world, a place in the middle can be better.

Two things are not in the model. A commit also waits for a disk, about a millisecond or less. And a transaction that touches rows with different leaders needs [an agreement between them](dtx-two-phase-commit), which means several such rounds one after the other.

Spanner, CockroachDB and YugabyteDB let you choose the regions of the copies, and where the leaders should be. Reads can be answered by the nearest copy, if one is content with a value that is a few seconds old.

## Afterwards

<details>
<summary>How long does a write take with three copies, and what does the farthest one contribute?</summary>

The way from the user to the leader and back, and the way from the leader to the nearest other copy and back. The farthest copy contributes nothing, as long as the other two answer.

</details>

<details>
<summary>Why are four copies no safer than three?</summary>

A majority of four is three. So only one may be missing, the same as with three copies.

</details>

<details>
<summary>Why should one also calculate the write time for the day on which a region is lost?</summary>

Then the majority has to be formed with copies that did not matter before. If they are far away, each write becomes much slower, on a day that is hard enough.

</details>
