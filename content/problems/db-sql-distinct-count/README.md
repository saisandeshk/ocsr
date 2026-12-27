---
name: db-sql-distinct-count
title: Three days of visitors do not add up
tags: [sql, aggregation, sets]
difficulty: Intermediate
---

## Statement

A swimming pool lets people in with a card. For each day, the manager wants to know how often somebody came in, and how many *different* people that were. Below the days there should be a line for all of them together. Adding up the column looks like the natural thing to do, and it counts whoever came on three days three times.

Write a query with one row for each day: `day`, the number of `visits`, and the number of different `visitors`. After the days comes one more row with the text `all` in the column `day`, and the same two numbers for the whole table.

### Example

```text output
+------------+--------+----------+
| day        | visits | visitors |
+------------+--------+----------+
| 2026-07-01 |      3 |        2 |
| 2026-07-02 |      2 |        2 |
| 2026-07-03 |      4 |        3 |
| all        |      9 |        4 |
+------------+--------+----------+
```

The visitors of the three days add up to 7. There were 4 people.

### Rules

- One card is one person.
- The days come in order, and `all` comes last.
- Days are texts of the form `2026-07-01`.

### Hints

<details>
<summary>Hint 1: different ones</summary>

`COUNT(card)` counts entries, and `COUNT(DISTINCT card)` counts different values.

</details>

<details>
<summary>Hint 2: two questions, one result</summary>

The last row is a query of its own, over the whole table and without groups. `UNION ALL` puts the rows of two queries below each other. They need the same number of columns.

</details>

<details>
<summary>Hint 3: the order at the end</summary>

A single `ORDER BY` after the last query sorts everything. Where does the text `all` stand in dictionary order, compared with a text that begins with a 2?

</details>

## Theory

### What can be added up, and what cannot

Visits are separate events. Each belongs to exactly one day, so the days add up to the whole:

$$3 + 2 + 4 = 9$$

Visitors are a *set* of people, and the sets of two days overlap. How many different people came on two days cannot be read off the two numbers. It could be anything between the larger number and the sum:

$$\max(a, b) \le |A \cup B| \le a + b$$

So every such number needs a look at the original rows: per day, per week, per month, each anew. "Daily visitors" and "monthly visitors" are two different numbers, and neither follows from the other.

## Explanation

The second query groups nothing. An aggregate without `GROUP BY` takes the whole table as one group and gives exactly one row, even for an empty table.

PostgreSQL has a word for the additional line: `GROUP BY ROLLUP (day)`. It counts the days and the whole in one go, and marks the last row with NULL in `day`. SQLite does not have it.

Counting different values is expensive. The database has to remember all values that it has seen, and for a billion visits this needs a lot of memory. If about one percent of error is acceptable, there are small summaries, such as *HyperLogLog*, which need a few kilobytes. And they can be put together: from those of the days follows the one of the month.

`COUNT(DISTINCT card)` skips NULL, like every aggregate of a column.

## Afterwards

<details>
<summary>Why can you not add up the different visitors of each day to get those of the week?</summary>

Whoever came on several days is counted on each of them. The sets overlap, and the numbers do not say by how much.

</details>

<details>
<summary>What does an aggregate without GROUP BY give for an empty table?</summary>

One row. `COUNT` is 0 in it, and `SUM`, `AVG`, `MIN` and `MAX` are NULL.

</details>
