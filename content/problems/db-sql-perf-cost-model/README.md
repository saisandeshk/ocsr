---
name: db-sql-perf-cost-model
title: When is reading everything cheaper?
tags: [sql, query-plans, performance]
difficulty: Intermediate
---

## Statement

There is an index, it fits the condition, and still the database reads the whole table. Mostly it is right. It compares two costs, and you can do the same.

The table `searches` has one row for each search: `pages` and `total` are the pages and rows of the table in which it searches, and `found` is the number of rows that it expects to find. The unit of cost is one page that is read in passing, in the order of the disk.

- Reading everything costs 1 for each page and 0.01 for each row that is looked at:

$$\text{scan} = \text{pages} + 0.01 \cdot \text{total}$$

- With the index, 3 pages are read on the way down, and then one page for each row that is found. These pages lie anywhere on the disk, so each costs 4. Looking at the rows costs 0.01 each, as before:

$$\text{index} = 4 \cdot (3 + \text{found}) + 0.01 \cdot \text{found}$$

Write a query with the columns `id`, `scan_cost`, `index_cost` (both rounded to two decimals) and `plan`. `plan` is `index` if the index is cheaper, and `scan` otherwise. Sort by `id`.

### Example

The searches 1 to 4 go to a table with a million rows. In search 4, the database expects 5,000 of them.

```text output
+----+-----------+------------+-------+
| id | scan_cost | index_cost | plan  |
+----+-----------+------------+-------+
|  1 |   20000.0 |      16.01 | index |
|  2 |   20000.0 |       92.2 | index |
|  3 |   20000.0 |    10839.0 | index |
|  4 |   20000.0 |    20062.0 | scan  |
|  5 |       1.9 |      16.01 | scan  |
|  6 |  300000.0 |   160412.0 | index |
+----+-----------+------------+-------+
```

### Rules

- If both cost the same, the plan is `scan`.
- Compare the costs before they are rounded.

### Hints

<details>
<summary>Hint 1: a name for the costs</summary>

In the same `SELECT` in which `scan_cost` gets its name, the name cannot be used yet. Compute the two costs in an inner query, or in a `WITH`, and compare them outside.

</details>

<details>
<summary>Hint 2: a text that depends on a condition</summary>

`CASE WHEN … THEN 'index' ELSE 'scan' END`.

</details>

## Theory

### Where the border lies

Let a table have $r$ rows on each page, and let the index find $m$ rows. For large numbers, the 3 pages of the way down and the 0.01 for each found row hardly matter. The index is cheaper as long as

$$4 m < \text{pages} \cdot (1 + 0.01\,r)$$

With 100 rows per page, the right side is $2 \cdot \text{pages}$, so $m$ must be less than half the number of pages. That is one row in 200, or 0.5 %. In search 4, the database expects exactly this share, and reads everything.

Many people expect the border at 10 or 20 %. But a page that is read for one row holds 99 others for which nobody has asked. If one row in 200 is wanted, and they are spread over the table, about 40 % of all pages are needed, and they have to be fetched one at a time.

## Explanation

The numbers 1, 4 and 0.01 are the ones that PostgreSQL begins with. It calls them `seq_page_cost`, `random_page_cost` and `cpu_tuple_cost`. They are no measured times but relations. On a hard disk, a page at a random place costs far more than 4, but many of them are in memory already. On an SSD, a random page is hardly slower, and many set the 4 to about 1.1 there. Then the index wins more often.

Search 5 shows the other end. The table has a single page. Whoever has read it has everything, and the way down through an index would be longer than the table. That is why a new index on a small test table is not used, and this does not say anything about the large one.

The formula for the index is the worst case, in which each row lies on another page. If the rows with equal values lie side by side, as orders of one day do in a table that is filled day by day, one page serves many of them. PostgreSQL measures this as `correlation` and lowers the cost accordingly.

Everything here depends on `found`, and that is an [estimate](db-sql-perf-statistics). If it is wrong by a factor of 100, the comparison is worthless, however good the formulas are.

## Afterwards

<details>
<summary>Why can reading a whole table be cheaper than an index?</summary>

With the index, nearly every row costs a page of its own, at a random place. Reading everything takes each page once, in order.

</details>

<details>
<summary>From which share of the rows on does an index stop paying off?</summary>

Often from less than one percent on, if the rows are scattered. It depends on how many rows fit on a page.

</details>

<details>
<summary>Why does the database ignore my index on a small table?</summary>

The table fits on a few pages. Reading them is less work than the way through the index.

</details>
