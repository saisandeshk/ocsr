---
name: pg-lock-queue
title: One command waits, and everybody stands behind it (the lock queue)
tags: [databases, concurrency, postgresql]
difficulty: Intermediate
---

## Statement

To add a column to a table takes a millisecond. A team does it at noon, and the whole shop stops for five minutes. Nothing was slow in the command itself. It had to *wait*: a report was reading the table, and the command needs the table for itself. In the meantime, all the customers got in line behind the command, though they would have got along very well with the report.

You will write this line. A `Lock` belongs to one table. Whoever wants to use the table asks for it in some *mode*. The dictionary `CONFLICTS` says which modes cannot be held at the same time: `CONFLICTS["change"]` is the set of all modes that do not get along with `"change"`. These are four of the eight table locks of PostgreSQL, under shorter names:

| here | in PostgreSQL | taken by |
| --- | --- | --- |
| `"read"` | `ACCESS SHARE` | `SELECT` |
| `"write"` | `ROW EXCLUSIVE` | `INSERT`, `UPDATE`, `DELETE` |
| `"index"` | `SHARE` | `CREATE INDEX` |
| `"change"` | `ACCESS EXCLUSIVE` | most forms of `ALTER TABLE` |

Write the class with two methods.

- `ask(who, mode)` returns `True` if `who` gets the lock at once. Otherwise `who` gets in line and the result is `False`. A request has to wait if it is in conflict with a lock that somebody holds, *or with a request that is waiting already*.
- `leave(who)` is called when `who` gives the lock back, and also when `who` has lost patience and leaves the line without ever having had it. It returns the list of those who get the lock now, in the order of the line.

`simulate(requests)` is given. Each request is `(arrival, duration, mode, patience)`. It returns how long each one has waited, or `None` for those who gave up.

### Example

A report reads for 300 seconds. At second 10, somebody wants to change the table. Every 20 seconds, a customer reads for a tenth of a second. In the second line, the change gives up after 2 seconds, and is tried again every 60 seconds.

```python
report = (0, 300, "read", None)
customers = [(t, 0.1, "read", None) for t in range(5, 105, 20)]
print(simulate([report, *customers, (10, 0.001, "change", None)]))

tries = [(t, 0.001, "change", 2) for t in range(10, 311, 60)]
print(simulate([report, *customers, *tries]))
```

```text output
[0, 0, 275.001, 255.001, 235.001, 215.001, 290]
[0, 0, 0, 0, 0, 0, None, None, None, None, None, 0]
```

In the first line, only one customer was served at once. In the second one, all of them were, and the change got through at its last try.

### Rules

- Nobody asks twice, and `leave` is only called for somebody who holds the lock or stands in line.
- A request does not wait for requests behind it.
- On `leave`, go through the line from the front. Somebody gets the lock if there is no conflict with those who hold it, including those who got it a moment ago, and none with those who are still waiting *in front*. So a person further back can be let in while one in front goes on waiting.
- When a person leaves the line, it may be that others get the lock, though nobody has given one back.
- The table of conflicts is symmetric.

### Hints

<details>
<summary>Hint 1: two collections</summary>

One for those who hold the lock, one for those who wait. Both have to know the mode of each person. The second one needs an order, and a dictionary keeps the order in which its keys came in.

</details>

<details>
<summary>Hint 2: the same question in both methods</summary>

"Can this mode go through?" is asked with a list of modes that are in the way: those held, and those waiting in front. In `leave`, build a new line while you walk through the old one.

</details>

## Explanation

Without the second condition, the one about the line, the command would *never* get its turn on a busy table. There would always be a reader who came later and gets along with the readers that are there. This is called *starvation*. So the queue is fair, and the price of the fairness is seen in the example. One long reader and one strong request together have the effect of a lock on the whole table, for as long as the *reader* takes.

It is worth remembering who is to blame. The report runs every day and disturbs nobody. The change takes a millisecond on a quiet table. Neither of them is slow, and only together do they stop the shop. If one looks for the slowest command, one finds the wrong thing.

The remedy in practice is a limit for the time in line. In PostgreSQL it is `SET lock_timeout = '2s'` before the change. If it does not get through in two seconds, it gives up, those behind it go on, and one tries again a little later. Tools that change tables of large sites do this for you.

What people like to forget in the code is the second use of `leave`. When someone gives up, no lock is released, so it seems that nothing has to be done. Yet those behind were waiting for this very person.

PostgreSQL has one more rule that is missing here. If somebody who holds a lock already asks for a stronger one, they are placed in front of those who wait for the lock that they hold. Otherwise, both would wait for each other at once.

## Afterwards

<details>
<summary>Why can adding a column stop all reads of a table, though it takes only a millisecond?</summary>

It needs a lock that is in conflict with everything, and waits until the longest reader is done. All requests that come after it are in conflict with it and wait too.

</details>

<details>
<summary>Why does the lock manager not let readers pass a waiting writer?</summary>

If there were always readers, the writer would never get its turn.

</details>

<details>
<summary>How do you change a table that is in use, without stopping everybody?</summary>

Set a short limit for the waiting time, and try again if it runs out. Before that, look for long transactions that have the table open.

</details>
