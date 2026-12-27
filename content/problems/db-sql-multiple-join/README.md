---
name: db-sql-multiple-join
title: Three gifts and two bills make six
tags: [sql, joins, aggregation]
difficulty: Advanced
---

## Statement

A club runs several projects. People donate money for a project, and a project has bills to pay. The board asks for one row per project: what has come in, and what has been spent. The data stand in three tables, and if one joins all three in one go, the result is a pile of money that does not exist.

Write a query with one row for each project: `project`, the sum of its donations as `raised`, and the sum of its bills as `spent`.

### Example

```text output
+------------+--------+-------+
| project    | raised | spent |
+------------+--------+-------+
| Choir      |     80 |     0 |
| Library    |      0 |    40 |
| Playground |    300 |   150 |
+------------+--------+-------+
```

### Rules

- A project without donations has `raised` 0, and one without bills has `spent` 0. It stays in the list.
- Two donations can have the same amount. Both count.
- The projects come in alphabetical order.

### Hints

<details>
<summary>Hint 1: look at the rows before the sum</summary>

Join the three tables without any `SUM`, for the Playground only. How many rows are there, and how often does each donation appear?

</details>

<details>
<summary>Hint 2: one row per project, on each side</summary>

A donation should never stand next to a bill. Add up the donations of each project first, and the bills of each project first. Then each side has one row per project, and the join cannot repeat anything.

</details>

## Theory

### Two lists that have nothing to do with each other

The Playground has 3 donations and 2 bills. A join puts together what has the same project. Every donation has the same project as every bill, so all pairs appear:

| donation | bill |
| --- | --- |
| 50 | 120 |
| 50 | 30 |
| 50 | 120 |
| 50 | 30 |
| 200 | 120 |
| 200 | 30 |

Six rows. Every donation stands there twice, because there are two bills, and every bill three times. The sums are $2 \cdot 300 = 600$ and $3 \cdot 150 = 450$.

In general, with $d$ donations and $b$ bills, the donations come out $b$ times too large and the bills $d$ times. If one of the two numbers is 1, half of the result is right, and with test data like that nobody notices.

## Explanation

Each of the two inner queries has one row per project. After that, the two `LEFT JOIN`s are harmless. It is the same rule as with [orders and their payments](db-sql-cte): bring every table to the kind of row that the result has, and join after that.

Does `DISTINCT` help? For counting, it does: `COUNT(DISTINCT d.id)` counts each donation once, however often it is repeated. For sums, it does not. `SUM(DISTINCT d.amount)` would take the two gifts of 50 for one.

There is also the way with a subquery in the `SELECT`, one for each number: `(SELECT SUM(amount) FROM donations d WHERE d.project_id = p.id)`. It is short and right. On large tables without an index, it is slow, since it searches the donations once for every project.

## Afterwards

<details>
<summary>A project has 4 donations and 3 bills. By how much are the sums wrong if all tables are joined at once?</summary>

There are 12 rows. Every donation counts 3 times and every bill 4 times.

</details>

<details>
<summary>Why does SUM(DISTINCT amount) not repair the sums?</summary>

It removes equal amounts, not repeated rows. Two different donations of 50 would count as one.

</details>

<details>
<summary>What is the reliable way to add up two side tables in one query?</summary>

Add up each of them by itself, to one row per project, and join the sums.

</details>
