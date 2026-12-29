---
name: dtx-percolator
title: One lock decides for all of them (Percolator)
tags: [distributed systems, transactions, snapshot isolation]
difficulty: Mastery
---

## Statement

[Two-phase commit](dtx-two-phase-commit) needs a coordinator whose log is never lost. Google's Percolator does without. The data lie in a store that can change one key at a time and nothing more, and the clients do the rest. If a client dies in the middle, the next one that comes along finds its locks and knows what to do.

The trick: one of the keys of a transaction is its *primary*. All locks point to it. Whether the transaction has happened is written in a single place, at the primary.

The store is given. Its counter `next_time()` gives out times, each greater than all before. It has three tables:

| table | key | value |
| --- | --- | --- |
| `data` | `(key, start)` | the value that the transaction which began at `start` wants to write |
| `lock` | `key` | `(start, primary)`: this transaction is at work here |
| `write` | `key` | a dictionary from the time of a commit to the `start` of its transaction |

Write a class `Transaction`.

- `Transaction(store)` takes the next time as its `start`.
- `get(key)` returns the value from its own `set`, if there was one. Otherwise it returns what was committed last *before* `start`: the newest entry of `write` below `start` says where in `data` the value lies. Without an entry, return `None`. If there is a lock on the key whose `start` is smaller than its own, settle this lock first, as described below.
- `set(key, value)` only remembers the value. The first key that is set is the primary.
- `prewrite()` goes through the keys in the order in which they were set. For each: settle the lock, if there is one. If `write` then holds a commit later than its own `start`, remove all its own locks and their data, and raise `Conflict`. Otherwise write the value into `data` and set the lock.
- `commit_primary()`: if its lock on the primary is gone, remove what is left of its locks and their data and raise `Conflict`. Otherwise take the next time, add the entry in `write` for the primary, remove its lock, and return the time.
- `commit_rest()` does the same for all other keys, with the same time.
- `commit()` does the three steps in this order. Without any `set`, it does nothing.

To *settle* a lock $(s, p)$ on a key that somebody has left there, look at the primary $p$:

- If `write` has an entry for $p$ with the start $s$, the transaction has happened. Add the entry with the same time for this key, and remove the lock.
- Otherwise it is given up. Remove its locks on this key and on the primary, and the data that belong to them.

### Example

Two clients die. The first one has only set its locks. The second one has come one step further.

```python
store = Store()
tx = Transaction(store)
tx.set("ann", 100)
tx.set("bob", 0)
tx.commit()
for steps in (1, 2):
    tx = Transaction(store)
    tx.set("ann", tx.get("ann") - 30)
    tx.set("bob", tx.get("bob") + 30)
    for step in (tx.prewrite, tx.commit_primary)[:steps]:
        step()
    print("left:", store.lock)
    later = Transaction(store)
    print(later.get("bob"), later.get("ann"), store.lock)
```

```text output
left: {'ann': (3, 'ann'), 'bob': (3, 'ann')}
0 100 {}
left: {'bob': (5, 'ann')}
30 70 {}
```

In both cases a lock was left on Bob's account. The reader looks at Ann's, the primary. The first time, nothing has happened. The second time, everything has, and the reader finishes the work.

### Rules

- A lock whose `start` is greater than that of the reader is left alone. Whatever comes of it is not for this reader.
- `prewrite` settles every lock that it meets, whatever its `start`.
- A client that is slow and not dead can have its locks taken away. It finds out in `commit_primary`, and nothing of it has happened.
- After a `Conflict`, neither locks nor data of this transaction are left on keys that it still had.
- `commit_rest` leaves out keys whose lock somebody else has settled already.
- No method is called twice, and none after a `Conflict`.
- `Conflict` and `Store` are given. Values are never `None`.

### Hints

<details>
<summary>Hint 1: a function for the locks of others</summary>

`get` and `prewrite` both have to settle locks. Write it once, as a function of the store and the key. Read its two cases again. Which of them is also the work of `commit_rest`?

</details>

<details>
<summary>Hint 2: what is mine?</summary>

A `start` belongs to one transaction only. So a lock is one's own exactly if its first number is one's own `start`. Ask that before removing anything: after some time, there may be the lock of somebody else.

</details>

<details>
<summary>Hint 3: the primary may be the key itself</summary>

If the lock that you settle lies on the primary, "this key" and "the primary" are one and the same. Then there is one lock to remove, and not two.

</details>

## Theory

### Why it is all or nothing

Follow a transaction with the keys $p$ and $k$, and let the client die after any step.

- Before the entry for $p$ is in `write`: whoever meets a lock finds no entry, and gives the transaction up. This also removes the lock on $p$, so even if the client is still alive, it cannot commit any more.
- After the entry is there: whoever meets the lock on $k$ finds it and adds the entry for $k$, with the same time. Nobody can take the entry for $p$ away again.

So there is one change, of one key, that decides. Before it, no reader can see anything of the transaction, and after it, none can miss any part. This step needs a store that can check a lock and write the entry *together* for a single key. Bigtable, on which Percolator was built, offers this for one key, and nothing for two.

### What the readers see

A reader with the start $r$ sees the commits with a time below $r$. Can it miss one of them, because the entry for its key is not written yet? Then the lock is still on the key, and the reader settles it before it looks. Can a new one appear later? Whoever has not yet taken its time will get one greater than $r$. So the picture of a reader is complete, and it stands still. This is called *snapshot isolation*.

### What it does not prevent

Two doctors are on duty, and one must stay. Each looks, sees the other one, and goes home. They change different keys, so there is no conflict, and nobody is left. This is called *write skew*. Snapshot isolation only checks what a transaction *writes*. To prevent it, one would have to check what it has read as well.

## Explanation

`settle` is the heart, and it serves three times: for a reader, for a writer, and for the transaction itself in `commit_rest`. When the primary is committed, the transaction treats its own other locks as if it had died and somebody else had found them. If a program has to be able to clean up after a crash anyway, the normal way can go through the same door.

Here a lock is given up as soon as somebody meets it. In Percolator, a client first checks whether the owner is still alive, and whether the lock is older than some limit. Otherwise two transactions could take each other's locks away for ever.

The counter is a single machine that all others ask. That sounds slow, and is not: it gives out times in large batches, about two million in each second in the paper of 2010. [Clocks with an interval](dtx-commit-wait) are the other way to get such times.

TiKV, the store below TiDB, works by this method.

## Afterwards

<details>
<summary>How does a client find out whether the transaction behind a foreign lock has happened?</summary>

The lock names the primary key. If there is an entry of this transaction among the commits of the primary, it has happened, and this key is brought up to date. If not, it is given up.

</details>

<details>
<summary>Why does the primary have to be committed first?</summary>

Its entry is the one that decides. If another key were committed first and the client died, others would find the primary without an entry, give the transaction up, and half of it would stay.

</details>

<details>
<summary>What is write skew?</summary>

Two transactions read the same things and change different ones. Each alone keeps a rule, such as "one doctor stays", and both together break it. Snapshot isolation lets it pass, because it only looks for two writes to the same key.

</details>
