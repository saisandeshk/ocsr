---
name: pg-vacuum-horizon
title: One forgotten session, and the table grows and grows (vacuum)
tags: [databases, transactions, postgresql]
difficulty: Advanced
---

## Statement

A counter in a table is increased ten times a second. Each time, PostgreSQL writes a new version of the row and leaves the old one, because someone may still be reading it. A cleaner, called `VACUUM`, removes the versions that nobody can see any more. One evening somebody opens a transaction, reads one row and goes home. In the morning the table with a single counter has 500,000 versions, and the cleaner has removed none of them.

How the cleaner decides can be seen from the data. It works with a single number, the *horizon*, and this is quick and careful. You will compare it with a rule that is exact.

A `Version` has a `value`, the number `xmin` of the transaction that has created it, and `xmax`, the number of the one that has ended it, or `None`. A `Snapshot` belongs to an open transaction that reads. It has `low`, `high` and `running`, as in [the problem about snapshots](pg-visible-version). `is_visible(version, snapshot, committed)` is loaded from there. `committed` is the set of all committed transactions, `running` the set of those that are still at work.

Write three functions.

- `horizon(snapshots, next_id)` returns the smallest `low` of all snapshots, or `next_id`, the next free number, if there are none.
- `keep_by_horizon(versions, snapshots, running, committed, next_id)` returns the list of the versions that stay. A version goes if its creator was rolled back, or if the transaction that ended it is committed *and its number is below the horizon*.
- `keep_exact(versions, snapshots, running, committed)` returns the list of those that somebody can still need. A version goes if its creator was rolled back, or if the transaction that ended it is committed and *none* of the open snapshots sees the version.

### Example

The counter was created by transaction 100 and changed by each one after it. One reader has an old snapshot, a second one a new one.

```python
committed = set(range(100, 1100))
versions = [Version(i, 100 + i, 101 + i) for i in range(999)]
versions.append(Version(999, 1099))
old = Snapshot(150, 150, frozenset())
new = Snapshot(1100, 1100, frozenset())

for snapshots in ([new], [old, new]):
    a = keep_by_horizon(versions, snapshots, set(), committed, 1100)
    b = keep_exact(versions, snapshots, set(), committed)
    print(horizon(snapshots, 1100), len(a), len(b), [v.value for v in b])
```

```text output
1100 1 1 [999]
150 951 2 [49, 999]
```

The old reader needs one version, number 49. For its sake, the horizon keeps 949 more that no one will ever read.

### Rules

- The versions stay in their order. Nothing that is passed in is changed.
- A transaction that is neither in `committed` nor in `running` was rolled back.
- If a version was ended by a transaction that is still running or was rolled back, it stays. It may be the current one.
- If the creator of a version is still running, the version stays.
- Whoever begins later takes a new snapshot. No version that you remove may be visible in it.

### Hints

<details>
<summary>Hint 1: sort out the cases first</summary>

There are three things that a creator can be: running, rolled back, committed. The same holds for the one that has ended the version, if there is one. In how many of these cases does it matter who is reading?

</details>

<details>
<summary>Hint 2: the difference between the two</summary>

Both functions agree in everything but the last question. So write a helper that takes this question as a function.

</details>

## Theory

### Why the horizon is safe

Take a version whose end $x$ is committed, with $x < h$, where $h$ is the smallest `low` of all snapshots. For every open snapshot, $x$ lies below its `low`, so $x$ had ended when it was taken, and the end counts. No snapshot that is open sees the version. A snapshot that is taken from now on finds $x$ ended as well. So nobody will see the version again.

The other direction does not hold. With $x \ge h$, some snapshot is *old*. This does not mean that it sees this version. The version may have been created after that snapshot, and ended before the next one.

### What the exact rule costs

For the horizon, one number is compared with each version. The exact rule asks each open snapshot about each version, that is $v \cdot s$ questions for $v$ versions and $s$ snapshots. For a table with a billion versions and some hundred readers, this matters.

## Explanation

The horizon is a property of the whole server, and not of the table that is being cleaned. The person who went home may have read a small table with settings. The cleaner has no way to know what they will read next, so nothing of what they could see may go, in any table of the same database.

This is behind a well-known surprise: a table is cleaned all the time, and grows nevertheless. In PostgreSQL, a session that has opened a transaction and does nothing is shown as `idle in transaction`. There is a time limit for it, `idle_in_transaction_session_timeout`, and it is off by default. Copies of the database that report back what their readers need can hold the horizon too, and so can forgotten *replication slots*.

Two errors are frequent in the rule itself. The first: to remove a version as soon as its end is committed, without looking at the readers. A report then loses rows in the middle of its work. The second: to keep what was rolled back until the horizon has passed. That is safe, but there is no reason to wait. Nobody ever saw such a version except its own transaction, and that is over.

PostgreSQL also counts the numbers of running transactions into its horizon, not only the snapshots, which is a little more careful than necessary. Some databases that hold everything in memory, SAP HANA for example, go the exact way for long chains, and look for gaps between the readers in which a version was born and has died.

## Afterwards

<details>
<summary>Why can a single open transaction keep a cleaner from removing anything?</summary>

All versions that ended after its snapshot was taken could still be needed by it, as far as one number can tell. The cleaner compares each version with the oldest snapshot in the whole database.

</details>

<details>
<summary>Is a version that is newer than the oldest snapshot always needed by somebody?</summary>

No. If it was created after the old snapshot and ended before the next one, nobody sees it. The horizon keeps it all the same, because one number cannot express the gap.

</details>

<details>
<summary>Which versions can be removed at once, whoever is reading?</summary>

Those whose creator was rolled back. No other transaction has ever seen them, and none will.

</details>
