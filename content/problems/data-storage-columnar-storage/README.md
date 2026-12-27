---
name: data-storage-columnar-storage
title: A column that says it once
tags: [databases, storage]
difficulty: Intermediate
---

## Statement

Most databases store a table row by row. For reports, there is another way: all values of a column lie next to each other, in a file of their own. A report that needs two columns out of fifty reads only these two. The rows fall apart, and only the *position* holds them together: value number 7 of every column belongs to row 7.

There is a second gain. If the table is sorted by country, the column of countries says "Lima" a million times in a row. It is enough to write it down once, with the number of repetitions. Such a piece is called a *run*.

Write two functions.

- `encode(values)` returns the runs of a column, a list of pairs `(value, count)` in order.
- `group_sum(runs, amounts)` adds up `amounts` for each value of the encoded column, and returns a dictionary from the value to its sum. `amounts` is an array with one number for each row. The first run belongs to its first `count` numbers, the second run to the next ones, and so on.

### Example

Row 5 is another row for Lima, away from the others. So Lima has two runs and one sum.

```python
city = ["Lima", "Lima", "Lima", "Oslo", "Oslo", "Lima"]
amounts = np.array([5.0, 1.0, 2.0, 10.0, 20.0, 4.0])
runs = encode(city)
print(runs)
print(group_sum(runs, amounts))
```

```text output
[('Lima', 3), ('Oslo', 2), ('Lima', 1)]
{'Lima': 12.0, 'Oslo': 30.0}
```

### Rules

- Two neighbors that are equal are in the same run. Without values, there are no runs.
- `group_sum` takes a whole run at once. A Python loop over single rows is too slow for the last test, which has 5 million of them in 100 runs.
- The sums are ordinary floats.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: encoding</summary>

Go through the values and look at the last run that you have. Either the next value makes it longer, or it begins a new one.

</details>

<details>
<summary>Hint 2: where does a run begin?</summary>

The runs do not say where they begin, only how long they are. If you walk through them, which number do you have to keep up to date?

</details>

<details>
<summary>Hint 3: a run is a slice</summary>

All rows of a run lie next to each other in `amounts` too. Which part of the array is it, and how does NumPy add it up?

</details>

## Theory

### What is read

A table has 100 million rows and 50 columns of 8 bytes. The sum per country needs two of them.

| | read |
| --- | --- |
| row by row | $10^8 \cdot 50 \cdot 8$ bytes = 40 GB |
| two columns | $10^8 \cdot 2 \cdot 8$ bytes = 1.6 GB |
| countries as runs, sorted by country | 0.8 GB, and 200 runs |

The third line saves more than reading. The question "which country?" is asked 200 times and not 100 million times. The query computes on the compressed data, and never unpacks them.

### Sorting decides

Runs are long only if equal values lie together. In a random order with $k$ equally frequent values, a run has a length of about $1 + 1/(k-1)$ on average, and the "compressed" column is often larger than before. A table can be sorted by one thing only, so one chooses a column that many queries ask for.

## Explanation

A position that is carried along is all that connects the two columns. If one of them lost a single value, every sum after it would be wrong, and nothing would show it.

A value can come up in several runs, so the sums have to be *added* to what is there. Whoever writes `sums[value] = …` keeps only the last run. With sorted data nobody notices.

Real column stores, such as Parquet files, DuckDB and ClickHouse, cut a table into blocks of many thousand rows and choose for each column and block how to store it: as runs, as short numbers that point into a list of values, or as differences. For each block they also keep the smallest and the largest value, and skip the block if a query cannot find anything in it.

The price is paid when a single row is wanted, or written. With 50 columns, it lies in 50 places. So shops and banks store by rows, and their reports run on a copy in columns.

## Afterwards

<details>
<summary>What ties the values of a row together in a column store?</summary>

Their position. The seventh value of each column belongs to the seventh row.

</details>

<details>
<summary>When does run-length encoding save space?</summary>

When equal values lie next to each other, for example in a column by which the table is sorted. In random order it can even need more.

</details>

<details>
<summary>For which work is a row store better?</summary>

For reading or writing single whole rows. In a column store, these are spread over as many places as there are columns.

</details>
