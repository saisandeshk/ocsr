---
name: db-sql-perf-explain-plan
title: The step that takes the time
tags: [sql, query-plans, performance]
difficulty: Advanced
---

## Statement

A query needs half a second, and you want to know why. `EXPLAIN ANALYZE` in PostgreSQL runs it and prints its steps as a tree, with a time next to each. The times are often misread, for two reasons. The time of a step includes the times of the steps below it. And if a step was run several times, the time is the average for *one* run.

The table `steps` holds such a plan. `parent` is the step that uses the result, and it is `NULL` for the last one. `loops` is the number of runs, and `ms` is the average time of one run, with everything below it:

```text
Sort                               loops=1     ms=480
  Nested Loop                      loops=1     ms=478
    Hash Join                      loops=1     ms=96
      Seq Scan on orders           loops=1     ms=70
      Hash                         loops=1     ms=12
        Seq Scan on customers      loops=1     ms=9
    Index Scan on order_lines      loops=9000  ms=0.04
```

Write a query with the columns `step` and `own_ms`: the time that each step has spent itself, in all its runs together, without the steps below it. The step with the largest time comes first.

### Example

```text output
+---------------------------+--------+
| step                      | own_ms |
+---------------------------+--------+
| Index Scan on order_lines |  360.0 |
| Seq Scan on orders        |   70.0 |
| Nested Loop               |   22.0 |
| Hash Join                 |   14.0 |
| Seq Scan on customers     |    9.0 |
| Hash                      |    3.0 |
| Sort                      |    2.0 |
+---------------------------+--------+
```

### Rules

- The steps *below* a step are the ones whose `parent` it is. What lies deeper is already in their times.
- `own_ms` is rounded to one decimal. Steps with the same `own_ms` are sorted by `id`.
- The table holds one plan. The numbers are such that no step is below zero.

### Hints

<details>
<summary>Hint 1: the time in all runs</summary>

First, compute for each step what all its runs took together. For the `Index Scan`, that is a lot more than it looks like.

</details>

<details>
<summary>Hint 2: what is to be taken off</summary>

For each step, you need the sum over its children. That is a grouping by `parent`, joined to the step, or a subquery that is asked for each step.

</details>

<details>
<summary>Hint 3: steps without children</summary>

A sum over no rows is `NULL`, and a number minus `NULL` is `NULL` as well. `COALESCE(…, 0)` helps.

</details>

## Theory

### Two traps in one plan

At first sight, `Sort` is the slowest step, with 480 ms, and `Index Scan` the quickest, with 0.04 ms. It is the other way round.

- `Sort` has waited 478 ms for the step below it. It has worked for 2.
- `Index Scan` was run 9,000 times, once for each row that came out of the `Hash Join`. That makes $9000 \cdot 0.04 = 360$ ms, three quarters of the whole query.

All own times together give the time of the topmost step. This is a good check: each millisecond is counted exactly once.

$$2 + 22 + 14 + 70 + 3 + 9 + 360 = 480$$

### What to do about it

Now one knows where to look. The index is quick. It is only asked too often. So the question is why there are 9,000 runs. Perhaps the database expected 10 rows from the `Hash Join` and chose the `Nested Loop` for that reason. Then the plan shows `rows=10` next to `actual rows=9000`, and the remedy is better [statistics](db-sql-perf-statistics) and not a quicker disk.

## Explanation

The time of a parent includes its children because the steps ask each other for rows. The [steps of a query](data-storage-query-pipeline) are nested calls, and the clock of the outer one keeps running while the inner one works.

PostgreSQL prints averages for one run so that the numbers can be compared with the estimates, which are also made for one run. `actual rows` is an average as well.

A frequent mistake is to take off *all* steps further down, and not only the direct children. Then the `Seq Scan on customers` is taken off the `Hash Join` twice, once by itself and once inside `Hash`.

There are programs and web pages that color a plan in this way. They do the same computation as your query. In plans with parallel workers it becomes harder, since several processes run at the same time and their runs are counted together.

## Afterwards

<details>
<summary>What does the time of a step in EXPLAIN ANALYZE include?</summary>

The step itself and everything below it, averaged over its runs.

</details>

<details>
<summary>A step takes 0.05 ms with loops=20000. How much is that?</summary>

One second. The time is for one run and has to be multiplied by the number of runs.

</details>

<details>
<summary>How do you find the step to begin with?</summary>

Multiply each time by the number of runs, and take off the same product of the direct children. The largest remainder is where the time goes.

</details>
