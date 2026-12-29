---
name: dbwal-aries-undo
title: The power fails again, in the middle of the repair (ARIES, redo and undo)
tags: [databases, recovery, transactions]
difficulty: Mastery
---

## Statement

After a crash, a database repairs its pages from the log. While it does so, the power fails again. Now some pages are repaired and some are not, and it all begins once more. If a change says "set the balance to 70", it does no harm to repeat it. If it says "add 30", as real changes inside a page often do, each one has to happen exactly once, however often the machine falls over. Two ideas of ARIES make sure of that. Every page carries the number of the last log record that it has seen. And whoever takes back a change writes that into the log as well.

The log is a list of `Record`s, and the *LSN* of a record is its place, counted from 1. A record has a `kind`, a transaction `tx`, and `prev`, the LSN of the record before of the same transaction (`None` for the first one). Two kinds change a page: they add the number `add` to the value of `row` on `page`.

- `"UPDATE"` is an ordinary change.
- `"CLR"` (compensation log record) takes back a change. Its `add` is that of the change with the other sign, and `undo_next` is the LSN of the next record of this transaction that is still to be taken back.

`disk` is a dictionary from page numbers to pairs `(lsn, rows)`: the LSN of the last change that the page contains, and a dictionary from rows to numbers. To assign to `disk[page]` writes a page as a whole. `log.append(record)` writes a record, and it is on the disk at once. The first pass, `analysis(log, start)`, is given. It returns the transaction table `tx -> (status, last)` and the dirty page table `page -> first`.

Write two functions.

- `redo(disk, log, pages)` makes all changes that are missing, *also those of transactions that will be taken back*. `pages` is the dirty page table. Go forward through the log from the smallest LSN in the table. Skip a record without reading the page if the page is not in the table or the LSN is smaller than the one there. Skip it as well if the page has seen this LSN already. Otherwise change the page and give it the LSN of the record.
- `undo(disk, log, transactions)` takes back all transactions with the status `"running"`. Of all records that are still to be looked at, take the one with the largest LSN, over all these transactions:
    - an `"UPDATE"`: append a `"CLR"`, change the page and give it the LSN of the CLR. The next one of this transaction is `prev`.
    - a `"CLR"`: change nothing. The next one is `undo_next`.
    - a `"BEGIN"`: append an `"END"`. The transaction is done.

`recover(disk, log, start)` puts the three passes together and is given.

### Example

`t1` moves 30 from `ann` to `bob` and is committed. `t2` has given 5 to `ann` and 9 to `cleo`. Page 1 was written early, with a change of `t2`. Page 2 was never written.

```python
log = [
    Record("CHECKPOINT_BEGIN"),
    Record("CHECKPOINT_END", tables=({}, {})),
    Record("BEGIN", "t1"),
    Record("UPDATE", "t1", 3, 1, "ann", -30),
    Record("BEGIN", "t2"),
    Record("UPDATE", "t2", 5, 1, "ann", 5),
    Record("UPDATE", "t1", 4, 2, "bob", 30),
    Record("COMMIT", "t1", 7),
    Record("UPDATE", "t2", 6, 2, "cleo", 9),
]
disk = {1: (6, {"ann": 75}), 2: (0, {"bob": 40, "cleo": 0})}
transactions, pages = analysis(log, 1)
redo(disk, log, pages)
print(disk)
undo(disk, log, transactions)
print(disk)
for record in log[9:]:
    print(record.kind, record.row, record.add, record.prev, record.undo_next)
```

```text output
{1: (6, {'ann': 75}), 2: (9, {'bob': 70, 'cleo': 9})}
{1: (11, {'ann': 70}), 2: (10, {'bob': 70, 'cleo': 0})}
CLR cleo -9 9 6
CLR ann -5 10 5
END None 0 11 None
```

### Rules

- `undo` appends the CLR first and changes the page afterwards. A crash may come between the two, and at any other moment.
- A CLR has the `tx`, `page` and `row` of the change. Its `prev` is the LSN of the last record of the transaction, which may be a CLR as well, and its `undo_next` is the `prev` of the change that it takes back. An `"END"` has the `tx` and `prev`.
- Give each page a new pair with a new dictionary. A pair that was read from `disk` is never changed.
- `undo` does nothing with transactions whose status is `"committed"`.
- Every page and row that the log names is on the disk. Every transaction that is not committed begins with a `"BEGIN"`, and the log is complete from there.
- If a crash comes in the middle, `recover` is called again with the same `start`, and with the disk and the log as they are then.

### Hints

<details>
<summary>Hint 1: the same change in both functions</summary>

"Add a number to a row and give the page a new LSN" is needed twice. Write it once. It reads the pair, makes a new dictionary, and assigns.

</details>

<details>
<summary>Hint 2: the next one to take back</summary>

Keep a dictionary from each open transaction to the LSN that it has to look at next. At first it is `last` from the table. `max` over its items finds the largest. A second dictionary remembers the last record of each transaction, for the `prev` of the new ones.

</details>

<details>
<summary>Hint 3: a second repair</summary>

Take the log of the example with one CLR at its end, and pages as they were at the first crash. Go through all three passes by hand. Which pass brings the effect of the CLR to the page? And what does `undo` do when it finds the CLR first?

</details>

## Theory

### Why exactly once

A page and its LSN are written together. So the page says for each record on its own whether it contains the change: it does if and only if the LSN of the page is at least that of the record. `redo` needs no other memory. If it is interrupted, the pages that were written say so themselves.

For taking back there is no such sign at first. A page with the LSN 9 does not say whether the change with the LSN 9 was made or taken back again. The CLR turns the taking back into an ordinary change with a new, larger LSN. From then on `redo` takes care of it like of any other.

And `undo_next` makes the way back shorter with each step. A transaction with $m$ changes gets exactly $m$ CLRs in its life, no matter how many crashes come. Without the pointer, one would have to take back the CLRs, and then take back that, and the log would grow with each crash.

### Why changes are made that are taken back at once

`redo` could look which transactions are committed and leave out the others. Then the page would have the LSN of a later, committed change, without having seen an earlier one of an open transaction. The LSN would not mean "all changes up to here" any more, and `undo` would subtract something that was never added. Repeating *everything* keeps the meaning of the number.

## Explanation

After `redo`, all pages are as they were in memory at the moment of the crash. From then on, a recovery and an ordinary rollback of a transaction are the same thing, and real databases use one program for both.

The order "largest LSN first" over all transactions means one pass backward through the log. For numbers that are added, the order would make no difference. For rows that move within a page, it does.

Three mistakes are frequent. The first: to append the CLR after the page has been changed. A crash between the two leaves a page without a trace of why it is different. The second: to take `undo_next` from the LSN of the change and not from its `prev`, and the same change is taken back twice. The third: to use `>` in place of `>=` when a page is compared with a record. The last change of every page is then made twice.

The method was published in 1992 by C. Mohan and others at IBM. SQL Server and Db2 work in this way. Pages would be written later in a real system, not at each change. Any moment is allowed once the log is on the disk.

PostgreSQL has a redo pass and no undo pass. A row that an open transaction has written stays where it is, and nobody can see it, because the transaction never committed. The price comes later: [somebody has to clean up](pg-vacuum-horizon).

## Afterwards

<details>
<summary>What does the LSN in a page make possible?</summary>

It says which changes the page contains: all up to this number. So a recovery can be repeated any number of times, and each change is made exactly once.

</details>

<details>
<summary>What is a compensation log record, and what does its pointer do?</summary>

It says that a change was taken back, and is itself never taken back. The pointer names the next change of the transaction that is still to be undone, so that after another crash the work goes on where it stopped.

</details>

<details>
<summary>Why does ARIES first repeat changes of transactions that it is going to undo?</summary>

The LSN of a page means "all changes up to here". If some were left out, that would be wrong, and the undo could take back a change that the page never got.

</details>
