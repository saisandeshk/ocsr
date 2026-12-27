---
name: db-sql-having
title: Before the sum, or after it?
tags: [sql, aggregation]
difficulty: Intermediate
---

## Statement

The shop wants to thank its good customers. A good customer has at least two orders that were *paid*, worth 100 or more together. Orders that were canceled do not count, neither for the number nor for the sum.

There are two conditions here, and they belong in different places. One is about a single order, the other about all orders of a customer.

Write a query that lists the good customers: `customer`, the number of their paid orders as `orders`, and the sum of these as `total`. The largest total comes first.

### Example

```text output
+----------+--------+-------+
| customer | orders | total |
+----------+--------+-------+
| Ben      |      3 |   150 |
| Ada      |      2 |   100 |
+----------+--------+-------+
```

Cem has bought for 300, but in a single order. Dora has 180, and 120 of that was canceled.

### Rules

- `status` is `'paid'` or `'canceled'`.
- Customers with the same total come in alphabetical order.
- 100 is enough.

### Hints

<details>
<summary>Hint 1: which question can be asked of one row?</summary>

"Was it paid?" can be answered for each order by itself. "Are there at least two?" cannot. The first belongs into `WHERE`, the second into `HAVING`.

</details>

<details>
<summary>Hint 2: the order of the clauses</summary>

`SELECT … FROM … WHERE … GROUP BY … HAVING … ORDER BY …`. The database works through them in nearly the same order, and only at the end comes the `SELECT`.

</details>

## Theory

### The way of the rows

1. `FROM` brings all orders.
2. `WHERE` throws out single rows. There are no groups yet, so no sums either.
3. `GROUP BY` makes the groups of what is left.
4. `HAVING` throws out whole groups. Here one can ask for `COUNT(*)` and `SUM(amount)`.
5. `SELECT` computes the columns, and `ORDER BY` sorts them.

A condition in the wrong place gives an error at best. At worst it gives another number.

## Explanation

If the condition on `status` were left out, Dora would come in with 180. If it stood in `HAVING`, as in `HAVING status = 'paid'`, SQLite would look at the status of *some* order of each group. The result then depends on luck, and no error appears. PostgreSQL refuses it.

There is another way that keeps canceled orders in the same query: `SUM(CASE WHEN status = 'paid' THEN amount ELSE 0 END)`. One needs it to show paid and canceled totals side by side.

`WHERE` is also the faster place: a row that is thrown out early is never put into a group.

## Afterwards

<details>
<summary>When does a condition belong into WHERE, and when into HAVING?</summary>

Into `WHERE` if a single row can answer it. Into `HAVING` if it is about a whole group, such as a count or a sum.

</details>

<details>
<summary>Why can WHERE not ask for SUM(amount)?</summary>

It works on single rows, before the groups are made. At this point, there is no sum yet.

</details>
