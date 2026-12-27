---
name: data-storage-query-pipeline
title: How many rows does each step read?
tags: [databases, generators, query-plans]
difficulty: Intermediate
---

## Statement

A database runs a query as a chain of small steps: read the table, keep some rows, sort them, stop after ten. The steps do not work one after the other on whole tables. The last one asks the one before it for *one* row, that one asks the one before it, and so on. So a query with `LIMIT 10` on a billion rows can be done after a few of them, or it can read them all. It depends on what stands in between.

Write `run(table, steps)`. `table` is any iterable of rows. `steps` is a list of pairs, in the order in which the rows go through them:

| Step | What it does |
| --- | --- |
| `("filter", test)` | hands on the rows for which `test(row)` is true |
| `("sort", key)` | hands on all rows, the smallest `key(row)` first |
| `("limit", n)` | hands on the first `n` rows |

The function returns the pair `(rows, counts)`. `rows` is the list of the rows that come out at the end. `counts` says how many rows were handed on: `counts[0]` by the table, `counts[1]` by the first step, and so on.

### Example

The delays of ten trains, in minutes. First any two that are more than 10 minutes late, then the two worst of them.

```python
delays = [3, 17, 0, 25, 8, 0, 41, 5, 12, 30]
late = ("filter", lambda minutes: minutes > 10)
print(run(delays, [late, ("limit", 2)]))
print(run(delays, [late, ("sort", lambda minutes: -minutes), ("limit", 2)]))
```

```text output
([17, 25], [4, 2, 2])
([41, 30], [10, 5, 2, 2])
```

### Rules

- A step asks for a row only when somebody asks *it* for one. After its last row, `limit` asks for no more.
- Rows with equal keys stay in their order.
- The same kind of step can occur several times.
- `table` is read once, from front to back. It can be without end, if the steps get along with that.

### Hints

<details>
<summary>Hint 1: generators</summary>

A generator does nothing until someone asks for the next value, and then it runs only up to the next `yield`. Write one for each kind of step, which takes the rows of the step before it: `def keep(rows, test): …`.

</details>

<details>
<summary>Hint 2: counting</summary>

Counting is a step as well. A generator that hands on every row and adds 1 to a place in a list can be put after each of the others.

</details>

<details>
<summary>Hint 3: one row too many</summary>

`for row in rows` asks for the next row *before* the loop body can check whether there were enough. Look at where your `limit` finds out that it is done. `itertools.islice` gets it right.

</details>

## Theory

### Steps that stream, steps that wait

`filter` and `limit` can hand on a row as soon as they have it. They hold one row at a time, and they *stream*. `sort` cannot do that. The smallest row might be the very last one, so it must have seen all rows before it hands on the first. Such a step *blocks*.

This is what the counts of the example show. Without the sort, the table is asked for four rows, and the fifth is never read. With the sort, all ten are read, although only two come out.

If a filter lets a share $p$ of the rows through, a `limit` of $n$ after it needs about $n / p$ rows from the table. For $n = 10$ and one row in a thousand, that is 10,000. If fewer than $n$ rows fit, the table is read to its end.

## Explanation

Nothing in the code decides how many rows are read. It follows from the way in which the steps ask each other. The filter does not know that there is a limit after it, and still it stops working, because nobody asks anymore.

A `limit` that takes one row too many looks harmless, since the result is right. But if no further row fits, the search for one more goes through all the rest of the table.

`EXPLAIN ANALYZE` in PostgreSQL shows the same numbers. Each step of the plan has its `actual rows`, next to the number that was expected.

There are two ways out if a sort is in the way. An index gives the rows in the right order, and then no sort is needed. That is why an [index on the right columns](db-sql-perf-indexing-basics) makes `ORDER BY … LIMIT` so quick. Without an index, all rows have to be read, but not all have to be kept. A database that knows the limit keeps only the best $n$ while it reads. PostgreSQL calls this a *top-N heapsort*.

## Afterwards

<details>
<summary>What does it mean that a step of a query blocks?</summary>

It has to read all its rows before it can hand on the first one. Sorting does that. Filtering does not.

</details>

<details>
<summary>When does LIMIT 10 make a query quick?</summary>

When all steps before it stream. Then they stop as soon as ten rows have come out. With a sort in between, the whole table is read.

</details>

<details>
<summary>How does the database get rid of the sort?</summary>

With an index that has the rows in the wanted order already.

</details>
