---
name: db-sql-cte
title: First one row per order, then join
tags: [sql, joins]
difficulty: Intermediate
---

## Statement

An order can be paid in several rates. If you join the orders with their payments, an order with three payments comes out three times, and the sum of all orders is wrong. The way out is to make the second table fit first: *one row per order*. A `WITH` clause gives this step a name, and the query can be read from top to bottom.

Write a query with one row for each order: its number as `order_id`, its `amount`, what has been `paid` so far, and what is still `open`. An order without any payment has paid 0.

### Example

```text output
+----------+--------+------+------+
| order_id | amount | paid | open |
+----------+--------+------+------+
|        1 |    300 |  300 |    0 |
|        2 |     80 |   50 |   30 |
|        3 |     40 |    0 |   40 |
+----------+--------+------+------+
```

### Rules

- The orders come in the order of their numbers.
- A payment whose order does not exist is left out.
- `paid` is never NULL.

### Hints

<details>
<summary>Hint 1: the first step alone</summary>

Write the query that gives the sum of the payments for each order, and look at its result. Then give it a name: `WITH sums AS (…)`. After that, `sums` can be used like a table.

</details>

<details>
<summary>Hint 2: the order that nobody has paid for</summary>

Order 3 has no row in `sums`. Which kind of join keeps it? And what stands in its place for `paid`? `COALESCE(x, 0)` turns NULL into 0.

</details>

## Theory

### What one row stands for

Before every join, say for each table what one of its rows stands for. In `orders`, it is one order. In `payments`, it is one payment. A join of the two has one row per payment, plus one for each order without any. The amount of the order stands in each of them, and `SUM(amount)` adds it up several times.

After `GROUP BY order_id`, a row stands for one order again. Now each order finds at most one partner, and the join cannot repeat anything.

This rule helps in every query: *bring both sides to the same kind of row first, then join.*

## Explanation

A *common table expression*, which is what `WITH` begins, lives only as long as its query. It costs nothing by itself: the database usually builds it into the rest, as if you had written a subquery. What it gives you is a name for each step, and that one can run each step alone and look at it.

Several steps are separated by commas, and each can use the ones before it:

```sql
WITH sums AS (…),
     late AS (SELECT … FROM sums …)
SELECT … FROM late;
```

Could one also join first and then group, as in `GROUP BY o.id, o.amount`? For one side table it works. As soon as a second one comes in, such as the returned parcels, each payment pairs up with each return, and both sums are wrong.

## Afterwards

<details>
<summary>A join with the payments makes the sum of the orders too large. What is the remedy?</summary>

Add up the payments of each order first, so that there is one row per order, and join after that.

</details>

<details>
<summary>What is a WITH clause good for?</summary>

It gives a step of the query a name. The query can be read in order, and every step can be run and looked at alone.

</details>
