---
name: db-sql-perf-partition-pruning
title: Which parts of the table have to be read?
tags: [sql, partitions, performance]
difficulty: Intermediate
---

## Statement

A large table is often stored in parts, for example one for each month. A search for a few days then has to read one part and can leave out all others. Leaving out is called *pruning*, and it is the reason why one makes parts at all. The database compares the days of the search with the days of each part, and this is your task.

The table `parts` has one row for each part: its first day `from_day`, the day `to_day` on which it is over, and its size in `pages`. The table `searches` has the days `from_day` and `to_day` of each search in the same way. The day `to_day` itself does not belong to it any more, in both tables.

Write a query with one row for each search: its `id`, the number of `parts` that it has to read, and the number of `pages` in them, sorted by `id`.

### Example

```text output
+----+-------+-------+
| id | parts | pages |
+----+-------+-------+
|  1 |     1 |   140 |
|  2 |     2 |   230 |
|  3 |     1 |   140 |
|  4 |     5 |   590 |
|  5 |     0 |     0 |
+----+-------+-------+
```

### Rules

- A part has to be read if at least one day belongs to both, to the part and to the search.
- A search that needs no part at all has 0 and 0.
- `from_day` is always before `to_day`. The parts do not overlap each other.

### Hints

<details>
<summary>Hint 1: when do they not meet?</summary>

Draw two lines, one for the part and one for the search, and push one along the other. There are only two ways in which they have nothing in common. Write both down as conditions, and then their opposite.

</details>

<details>
<summary>Hint 2: a search without parts</summary>

A search in 2025 finds no partner in the join, and still it needs its row. Think about what `COUNT` and `SUM` give for it.

</details>

## Theory

### When two ranges meet

A part and a search have no day in common if one of them is over before the other begins:

$$\text{part.to} \le \text{search.from} \quad \text{or} \quad \text{search.to} \le \text{part.from}$$

The opposite of "one or the other" is "neither of them", so they meet exactly if

$$\text{part.to} > \text{search.from} \quad \text{and} \quad \text{part.from} < \text{search.to}$$

Each condition compares a beginning with an end. Many write the beginning against the beginning instead, `part.from >= search.from`, and the same for the ends. This finds only the parts that lie *completely* inside of the search. The search from January 20 to February 10 would then find nothing at all.

### Why the end is left out

With "until February 1, not included", the months fit together without a gap and without an overlap, and nobody has to know how many days a month has. The comparison is `<`, and a search that ends on February 1 does not touch the part of February. It is the same for times, where "until 23:59:59" leaves out the last second.

## Explanation

The condition belongs into the `ON` of a `LEFT JOIN`. In a `WHERE`, it would throw away the search that has found nothing. `COUNT(*)` would count 1 for that row, so a column of `parts` has to be counted. `SUM` gives `NULL` there, and `COALESCE` turns it into 0.

PostgreSQL makes such parts with `PARTITION BY RANGE (day)`, and there, too, the upper end does not belong to the part. It can only prune if the condition compares the column itself:

| Condition | Parts that are read |
| --- | --- |
| `day >= '2026-03-01' AND day < '2026-04-01'` | one |
| `to_char(day, 'YYYY-MM') = '2026-03'` | all |
| `customer_id = 17` | all |

In the second line, the database would have to understand what `to_char` does to a range of days, and it does not try. An ordinary index has the same problem: a function around the column makes it useless. The third line shows the price of having parts. A search that says nothing about the day has to ask every one of them, and becomes slower than before.

The parts can also lie on different computers. Then they are called *shards*, and a search that cannot be pruned waits for the slowest of all computers.

Another gain has nothing to do with searching. To delete the oldest month, one drops its part. That takes a moment, where a `DELETE` would have to touch each row.

## Afterwards

<details>
<summary>How do you test whether two ranges overlap?</summary>

Each has to begin before the other one ends: `a.from < b.to AND b.from < a.to`, if the ends are not included.

</details>

<details>
<summary>What is partition pruning?</summary>

The database leaves out the parts of a table in which no row can fit the condition.

</details>

<details>
<summary>Why does a function around the column prevent pruning?</summary>

The borders of the parts are values of the column. The database cannot tell which results the function has for a whole range of them.

</details>
