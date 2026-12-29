---
name: dbwal-two-rules
title: Two rules, and no crash can hurt (write-ahead log)
tags: [databases, recovery, transactions]
difficulty: Advanced
---

## Statement

Changes are made to pages in memory, and the pages are written to the disk at some time later. At which time? A database that is fast allows two things that look careless. If memory is short, it writes a page to the disk whose changes are *not* committed yet. And when a transaction commits, it does *not* write the pages. So a crash can leave a change on the disk that must not be there, and a change can be missing that was promised.

Both are repaired from a *log*, in which each change stands with the old and the new value. It works if two rules are kept:

- Before a page goes to the disk, the log entries of its changes must be on the disk. Otherwise nobody could take them back.
- Before a commit is reported as done, all entries of the transaction must be on the disk. Otherwise nobody could make them again.

A `Log` is given. `log.append(entry)` adds an entry in memory. `log.flush()` brings all entries to the disk. `log.saved` is the list of those that are there, and the only part that survives a crash. The entries are tuples: `("change", tx, page, before, after)` and `("commit", tx)`.

Write a class and a function. A page holds a single value here. `disk` is a dictionary from page to value, and assigning to it writes the page.

`Database(disk, log)`:

- `read(page)` returns the current value, also if it is only in memory.
- `write(tx, page, value)` notes the change in the log and makes it in memory.
- `commit(tx)` ends a transaction. When it returns, the changes are safe.
- `evict(page)` writes the page to the disk, if it was changed in memory since the last time, and forgets it.

`recover(disk, saved)` is called after a crash with what is left: the disk and `log.saved`. It brings the disk to the state in which all committed transactions have happened, and nothing of the others.

### Example

30 go from one account to the other. The page of `ann` is written early, because its place in memory is needed. Then the power fails, before the commit or after it.

```python
for committed in (False, True):
    disk, log = {"ann": 100, "bob": 40}, Log()
    db = Database(disk, log)
    db.write("t1", "ann", db.read("ann") - 30)
    db.write("t1", "bob", db.read("bob") + 30)
    db.evict("ann")
    if committed:
        db.commit("t1")
    found = dict(disk)
    recover(disk, log.saved)
    print(found, "->", disk)
```

```text output
{'ann': 70, 'bob': 40} -> {'ann': 100, 'bob': 40}
{'ann': 70, 'bob': 40} -> {'ann': 70, 'bob': 70}
```

The disk looks the same in both cases, and is wrong in both. The log decides in which direction it is repaired.

### Rules

- `commit` calls `flush` exactly once and writes no page.
- `evict` calls `flush` only if there is an entry for this page that is not on the disk yet. If the page was not changed since it was read or written last, it does nothing with the disk.
- No other function flushes the log or writes to the disk. `log.flush()` always saves everything that was added so far.
- A page is changed by one transaction at a time: another one changes it only when the first has committed. A transaction may change a page several times.
- `recover` works if it is called again after a crash in its middle. It changes only the disk, and `saved` stays as it is.
- Each page exists on the disk from the beginning.

### Hints

<details>
<summary>Hint 1: how does evict know whether the log has to be flushed?</summary>

Remember for each page in memory how many entries the log had after its last change. Compare that with the number of entries that are saved.

</details>

<details>
<summary>Hint 2: two passes</summary>

First go forward through the log and make *every* change again. The disk is then as the memory was at the end of the saved log. Which changes have to be taken back now, and in which order?

</details>

<details>
<summary>Hint 3: a transaction that changes a page twice</summary>

From 1 to 2, and from 2 to 3. If you take these back from the beginning to the end, you end with 2.

</details>

## Theory

### Which rule protects what?

| if the crash comes and | then recovery needs | which is there, because |
| --- | --- | --- |
| a change of an open transaction is on the disk | the *old* value | its entry was saved before the page |
| a change of a committed transaction is not on the disk | the *new* value | its entry was saved before the commit |

A database that never writes open changes early needs no old values, and one that writes all pages at each commit needs no new ones. Neither is used much. The first has to keep all changes of a large transaction in memory. The second makes each commit wait for many pages, all over the disk.

### Why the log is cheap

A commit now waits for one write at the end of one file. The pages are written when it suits, and a page that was changed a hundred times is written once.

## Explanation

The number of log entries at the last change of a page is what real databases store in the page itself, as its LSN. The first rule becomes one comparison: write the page only if the log is saved up to this number.

`recover` first repeats everything, also changes of transactions that did not commit, and then takes those back, from the last to the first. One could also skip them in the first pass. In this small setting both are right. For real pages, which hold rows of many transactions, repeating everything first is the simpler and safer way, and [ARIES](dbwal-aries-undo) is built on it.

Assigning a value that is there already does no harm, so a second `recover` after a crash finds the same end. That holds because the entries say *what* the value was and will be. An entry of the form "add 30" would need more care.

A frequent mistake is to flush in `write`, to be safe. It is correct, and each change then waits for the disk. The two rules say exactly when waiting is necessary, and it is less often than one thinks.

A log that grows forever makes each recovery longer. A *checkpoint* writes down from which entry on it has to be read.

## Afterwards

<details>
<summary>What are the two rules of a write-ahead log?</summary>

The log entries of a change are on the disk before the changed page is. And all entries of a transaction are on the disk before its commit is reported.

</details>

<details>
<summary>Why does a database not write the changed pages when a transaction commits?</summary>

They lie all over the disk, and each commit would wait for all of them. One short write at the end of the log is enough to make the changes again if they are lost.

</details>

<details>
<summary>After a crash, what is made again, and what is taken back?</summary>

Changes of committed transactions that did not reach the disk are made again from the new values in the log. Changes of the others that did reach it are taken back with the old values, the last one first.

</details>
