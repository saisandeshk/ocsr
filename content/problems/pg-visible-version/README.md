---
name: pg-visible-version
title: Committed, and still not to be seen (a snapshot)
tags: [databases, transactions, postgresql]
difficulty: Intermediate
---

## Statement

A report adds up a whole warehouse and takes ten minutes. Meanwhile goods are moved from shelf to shelf. The report must not count a box twice, or miss it, and nobody wants to stop the work for it. So PostgreSQL never writes over a row. A change adds a new *version*, and the old one stays. Every reader then has to find out which of the versions is meant for them. To do this, they need no copy of anything, only three small facts noted at the beginning.

Transactions have increasing numbers. A `Version` of a row has a `value`, the number `xmin` of the transaction that has created it, and `xmax`, the number of the one that has ended it by a change or a deletion (`None` if there is none).

A `Snapshot` is what a reader notes at the start: `low`, `high`, and the set `running`.

- `high` is the next number that nobody has yet. All from there on belong to the future.
- `running` are the transactions that have a number and have not ended.
- `low` is the smallest number in `running`, or `high` if nobody is running. Everything below it has ended.

Whether a transaction that has ended was committed or rolled back stands in one place, the *commit log*. Here it is `committed`, the set of the numbers of all committed transactions. It is always up to date, also with those that were committed after the snapshot.

Write three functions.

- `take(running, high)` returns the `Snapshot`.
- `is_visible(version, snapshot, committed, me=None)` returns `True` if the reader sees this version. `me` is the reader's own number, or `None` if the reader changes nothing and has no number.
- `read(versions, snapshot, committed, me=None)` returns the value that the reader sees among all versions of a row, or `None` if there is none for them.

### Example

Transaction 21 moves 8 boxes from north to south. The report starts in the middle of it. Then 21 commits, and 22 sells 3 boxes of the south.

```python
north = [Version(20, 7, 21), Version(12, 21, None)]
south = [Version(5, 7, 21), Version(13, 21, 22), Version(10, 22, None)]
report = take({21}, 22)
print(report)

later = take(set(), 23)
committed = {7, 21, 22}
for snapshot in (report, later):
    seen = [read(shelf, snapshot, committed) for shelf in (north, south)]
    print(seen, sum(seen))
```

```text output
Snapshot(low=21, high=22, running=frozenset({21}))
[20, 5] 25
[12, 10] 22
```

The report reads after 21 and 22 have committed, and still sees 25 boxes, as they were at its beginning.

### Rules

- A transaction counts for a reader if it had ended when the snapshot was taken, and if it is committed. The reader's own number `me` always counts.
- A version is visible if its creator counts, and if it has no `xmax` or its `xmax` does not count.
- A number that is neither in `committed` nor running belongs to a transaction that was rolled back.
- A reader's own number may be in `running`, and it may also be `high` or greater.
- Of the versions of a row, a reader sees at most one.
- `running` in the snapshot is a `frozenset`. It must not change if the set that was passed in changes later.

### Hints

<details>
<summary>Hint 1: one question, asked twice</summary>

"Does this transaction count for me?" is asked for the creator and then for the one that ended the version. Write it as a small function of its own.

</details>

<details>
<summary>Hint 2: what does the commit log not know?</summary>

Transaction 21 is in `committed` when the report reads. Which two facts in the snapshot say that it must not count all the same?

</details>

## Explanation

"Committed" is a fact about the world as it is now. "Visible" is a fact about the world as it was at a certain moment. The snapshot turns one into the other, so it has to be asked as well as the commit log. A program that asks only the commit log passes many tests. It fails when somebody commits while a report is running, and then the report shows the north before the move and the south after it.

A rollback costs next to nothing in this design. The versions of the transaction stay where they are, and its number never appears among the committed ones. An `xmax` of such a transaction means nothing either: the version that it wanted to end goes on living.

To take a snapshot costs the same for a table of any size. It depends on how many transactions are at work. PostgreSQL sets `high` a little lower, to one more than the newest number that has *ended*. All numbers from there on are either running or not used yet, so nothing changes in what a reader sees.

With the isolation level Read Committed, each statement takes a new snapshot. With Repeatable Read, the first one is kept until the end. The rule for a version is the same.

Nobody has said when old versions go away. This is [a question of its own](pg-vacuum-horizon).

## Afterwards

<details>
<summary>What does a snapshot in PostgreSQL consist of?</summary>

Two numbers and a list: everything below the first had ended, everything from the second on had not begun or not ended, and the list names those in between that were still running.

</details>

<details>
<summary>Why is it not enough to look whether the creator of a version has committed?</summary>

It may have committed after the reader began. Then the reader would see one part of the data from before and another from after.

</details>

<details>
<summary>What happens to the versions of a transaction that is rolled back?</summary>

At first nothing. Its number is not among the committed ones, so nobody sees them, and versions that it had ended are still seen by everybody. They are cleared away later.

</details>
