---
name: dbwal-aries-analysis
title: What was going on when the power failed? (ARIES, the analysis)
tags: [databases, recovery, transactions]
difficulty: Advanced
---

## Statement

The power failed, and the memory is gone. On the disk are the log, and pages of which nobody knows how old they are. Before anything is repaired, two questions have to be answered from the log. Which transactions had not finished, so that they have to be taken back? And how far back do changes lie that may be missing on the disk? The method that nearly all databases use for this is called ARIES, and answering these questions is the first of its three passes.

To read the whole log would take days. So the running database writes a *checkpoint* from time to time. It does not stop anybody and writes no pages. It only notes who is at work and which pages are not on the disk yet. While it collects that, others go on writing into the log. So a checkpoint has a beginning and an end, with records of others between them, and what it says may be out of date when it is written.

The log is a list. The number of a record, its *LSN*, is its place, counted from 1. A `Record` has a `kind`, the name `tx` of its transaction and a `page`, as far as it has them:

| kind | says |
| --- | --- |
| `"BEGIN"` | the transaction starts |
| `"UPDATE"`, `"CLR"` | it has changed a page (a CLR takes back a change) |
| `"COMMIT"` | it is committed |
| `"END"` | it is completely done, committed or taken back |
| `"CHECKPOINT_BEGIN"` | a checkpoint starts |
| `"CHECKPOINT_END"` | its result, in `tables` |

`tables` is a pair of two dictionaries. The first is the *transaction table*: `tx -> (status, last)`, where the status is `"running"` or `"committed"` and `last` is the LSN of the last record of the transaction. The second is the *dirty page table*: `page -> first`, the LSN of the first change since the page was written to the disk.

Write two functions.

- `analysis(log, start)` returns the two tables as they were at the crash, as far as the log can tell. `start` is the LSN of the last `"CHECKPOINT_BEGIN"` whose end is in the log. Read from there to the end:
    1. A record of a transaction puts it into the table, with its LSN as `last`. A `"COMMIT"` makes its status `"committed"`. Until then it is `"running"`. An `"END"` removes it.
    2. A record that changes a page puts the page into the other table, with its LSN, if it is not there yet.
    3. A `"CHECKPOINT_END"` adds what the checkpoint knew. You have to find out what counts if the table and the records since `start` say different things.
- `plan(transactions, pages)` returns the pair of the sorted list of the transactions that have to be taken back, and the LSN at which the second pass has to begin: the smallest one in the dirty page table, or `None` if that is empty.

### Example

```python
tables = {"t1": ("running", 2), "t2": ("running", 4)}, {7: 2}
log = [
    Record("BEGIN", "t1"),            # 1
    Record("UPDATE", "t1", page=7),   # 2
    Record("BEGIN", "t2"),            # 3
    Record("UPDATE", "t2", page=8),   # 4
    Record("CHECKPOINT_BEGIN"),       # 5
    Record("COMMIT", "t1"),           # 6
    Record("END", "t1"),              # 7
    Record("CHECKPOINT_END", tables=tables),  # 8
    Record("UPDATE", "t2", page=9),   # 9
    Record("BEGIN", "t3"),            # 10
    Record("UPDATE", "t3", page=7),   # 11
    Record("COMMIT", "t3"),           # 12
]
transactions, pages = analysis(log, 5)
print(transactions)
print(pages)
print(plan(transactions, pages))
```

```text output
{'t2': ('running', 9), 't3': ('committed', 12)}
{7: 2, 9: 9}
(['t2'], 2)
```

The checkpoint still says that `t1` is running, though its end was written before. And the second pass begins at 2, before the checkpoint, because page 7 has not been written since then.

### Rules

- The tables of a checkpoint describe some moment between its beginning and its end. For a transaction that has a record in between, the record is right, also if the transaction has ended. For a page that is in both, the smaller LSN counts.
- A page may be in the result although it is on the disk already. The log does not say when pages are written, so nobody can know.
- Other checkpoints that began after `start` and have no end change nothing. Only one `"CHECKPOINT_END"` comes after `start`.
- A committed transaction without an `"END"` stays in the table with the status `"committed"`. It is not taken back.
- Neither the log nor the tables in it are changed.

### Hints

<details>
<summary>Hint 1: an ended transaction must not come back</summary>

If you remove `t1` at its end and then look whether it is in your table, it looks like one that you have never seen. What do you have to remember besides the table?

</details>

<details>
<summary>Hint 2: two dictionaries that grow</summary>

For the pages, `setdefault` does what the second step asks for. When the checkpoint is added, both sides may have the page. For the transactions, the checkpoint is only asked about those that no record has mentioned.

</details>

## Theory

### Why the smaller number is right for a page

The number says from where on changes may be missing on the disk. If it is too small, the second pass looks at some records for nothing. If it is too large, a change is lost. So wherever the log leaves a doubt, the smaller number is taken.

The checkpoint can know of an old change: page 7 was changed at LSN 2, long before `start`, and a scan that begins at 5 would never see that.

### Why there may be too many pages, and never too few

Each change stands in the log, so a page that was changed after `start` is always found. That a page was written to the disk is not in the log, so it is not removed from the table. The table is a list of *suspects*. The next pass looks at each of them, and the page itself says which change it has seen last.

## Explanation

The set of all transactions that a record has mentioned is what this problem is about. Without it, the first idea is "add the transaction from the checkpoint if it is not in the table". For a transaction that ended between the beginning and the end of the checkpoint, this is wrong: it comes back as running, and is then taken back though it had committed. The mistake needs a crash at a bad moment to show itself. Such errors are found by running the recovery for a crash after every single record.

The simplest way around it would be to stop everybody during a checkpoint. Then nothing lies between the two records. This is called a *sharp* checkpoint, and with some gigabytes of changed pages it stops the database for seconds.

If a page is changed all the time, it may never be written, and its first change moves further and further into the past. Then the second pass has a long way. So a database also writes pages in the background, the ones with the oldest changes first.

The next two passes are in [the second part](dbwal-aries-undo). PostgreSQL does it in another way: its checkpoint does write all changed pages, slowly, and it needs no list of them. It also has nothing to take back, because it keeps old versions of rows.

## Afterwards

<details>
<summary>What are the two results of the analysis pass, and what are they used for?</summary>

The transactions that were not finished, which have to be taken back, and the pages whose last changes may be missing on the disk. The smallest LSN of these pages says where the next pass begins.

</details>

<details>
<summary>Why can the second pass begin before the last checkpoint?</summary>

The checkpoint does not write pages. It only notes since when each of them has not been written. Changes that are older than the checkpoint may therefore be missing on the disk.

</details>

<details>
<summary>Why does the analysis list pages that are on the disk already, and why is that harmless?</summary>

The log does not say when a page was written. Each page carries the LSN of its last change, so the next pass sees that nothing is missing.

</details>
