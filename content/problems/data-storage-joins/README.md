---
name: data-storage-joins
title: A join that does not fit into memory
tags: [databases, joins, hashing]
difficulty: Advanced
---

## Statement

To join customers with their orders, a database puts the customers into a dictionary and then looks up the customer of each order. That is quick, as long as the dictionary fits into memory. If it does not, the work can be cut into pieces. Both tables are split into parts by the hash of the key. Rows with the same key have the same hash, so they end up in parts with the same number. Then each pair of parts is a small join of its own.

Write `join(small, large, parts, disk)`, a generator.

- `small` and `large` are iterables of rows. A row is a tuple, and its first entry is the key.
- `parts` is the number of parts.
- `disk` is an object with two methods. `disk.append(name, row)` writes a row to the end of the file `name`. `disk.read(name)` goes through the rows of a file, in the order in which they were written. The name can be anything that fits into a dictionary, for example `("small", 3)`. A file that was never written is empty.

For each row of `small` and each row of `large` with the same key, it yields one tuple: the row of `small`, followed by the row of `large` without its key.

### Example

There are two parts. Below the result, you see what was written into the files.

```python
customers = [(1, "Ana"), (2, "Ben"), (3, "Cleo"), (4, "Dan")]
orders = [(3, "lamp"), (1, "desk"), (3, "chair"), (9, "rug"), (4, "shelf")]
disk = Disk()
for row in join(customers, orders, 2, disk):
    print(row)
for name, rows in sorted(disk.files.items()):
    print(name, rows)
```

```text output
(4, 'Dan', 'shelf')
(3, 'Cleo', 'lamp')
(1, 'Ana', 'desk')
(3, 'Cleo', 'chair')
('large', 0) [(4, 'shelf')]
('large', 1) [(3, 'lamp'), (1, 'desk'), (3, 'chair'), (9, 'rug')]
('small', 0) [(2, 'Ben'), (4, 'Dan')]
('small', 1) [(1, 'Ana'), (3, 'Cleo')]
```

### Rules

- Both tables can be larger than the memory. Read each of them once, and write each row to the disk once, before you read anything back.
- In memory, there is never more than one part of `small`. Before the next one is read, its partner of `large` has been worked through.
- With many different keys, the parts are about equally large.
- A key can occur several times in both tables. Rows without a partner are left out.
- The order of the result does not matter, and how the files are called does not either.

### Hints

<details>
<summary>Hint 1: which part?</summary>

`hash(key) % parts` gives the same number for the same key, in both tables. Nothing else is needed to keep partners together.

</details>

<details>
<summary>Hint 2: one pair of parts</summary>

Part 3 of `small` goes into a new dictionary, from the key to the list of its rows. Then go through part 3 of `large` and look up each key. What happens to the dictionary after that?

</details>

## Theory

### What it costs

If both tables have $B$ pages together, a join in memory reads $B$ pages. The version in parts reads them, writes them, and reads them again: $3B$. That is three times as much, but it stays three times as much for tables of nearly any size. A dictionary that is larger than the memory would need a page from the disk for nearly every single order.

With $p$ parts, the dictionary shrinks to about $1/p$ of `small`. While splitting, one page has to be kept open for each part. So a memory of $M$ pages can handle about $M$ parts of $M$ pages each: a `small` of $M^2$ pages. With 1,000 pages of 8 KB, which are 8 MB, that is already 8 GB.

### When a part does not get smaller

The parts are equally large only if no key is very frequent. If half of all rows of `small` have the same key, they all go into the same part, for any hash and any number of parts. This is called *skew*, and splitting once more does not help against it.

## Explanation

The hash does not need to be a good one for the result to be right. If all rows ended up in one part, the join would still be correct, and only the memory would be too small. What must never happen is that the two tables are split in different ways. Then partners would miss each other, without any error message.

The smaller table goes into the dictionary, because only its parts have to fit. Of the larger one, a single row is in memory at a time.

This method is called the *Grace hash join*, after a Japanese database machine of the 1980s. PostgreSQL does the same with what it calls batches. `EXPLAIN ANALYZE` shows their number: `Batches: 1` means that everything fitted into memory (`work_mem`). It has one more trick. The first batch is not written to the disk but joined at once.

Distributed systems do the same with computers in place of files. Each row is sent to the computer that is responsible for the hash of its key. There it is called a *shuffle*, and it is often the most expensive part of a large query.

## Afterwards

<details>
<summary>Why do partners always meet when both tables are split by the hash of the key?</summary>

Equal keys have equal hashes, so they get the same part number in both tables.

</details>

<details>
<summary>How many times is each row read and written in a join by parts?</summary>

Read, written, and read again. That is about three times the work of a join in memory.

</details>

<details>
<summary>What is skew?</summary>

A key, or a few of them, with a large share of the rows. They all land in the same part, which may then still be too large for the memory.

</details>
