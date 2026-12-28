---
name: db-sql-nth-highest
title: The second highest bid
tags: [sql, subqueries]
difficulty: Advanced
---

## Statement

In some auctions, everyone hands in one closed envelope. The highest bid wins, but the winner pays only the *second highest*. It sounds strange, and it has a good effect: nobody gains by bidding less than the thing is worth to them.

Write a query with one row for each lot: its name as `lot`, and as `price` the second highest bid for it.

- If two people have both offered the highest amount, the second highest bid is the same amount.
- If there are fewer than two bids, `price` is NULL.

### Example

```text output
+-------+-------+
| lot   | price |
+-------+-------+
| Clock |    75 |
| Vase  |    60 |
| Map   |  NULL |
| Stool |  NULL |
+-------+-------+
```

There were two bids of 60 for the vase, one for the map, and none for the stool.

### Rules

- Every lot appears once.
- The lots come in the order of their numbers.

### Hints

<details>
<summary>Hint 1: for one lot</summary>

Sort the bids for lot 1 from the highest down. You want one row, and one has to be skipped before it.

</details>

<details>
<summary>Hint 2: for every lot</summary>

This small query can stand in the `SELECT`, in parentheses, as if it were a column. It has to know which lot the row outside is about, as with the [rents of a district](db-sql-correlated).

</details>

## Theory

### No row becomes NULL

A subquery in the place of a value has to give a value. If it finds one row, that is the value. If it finds none, the value is NULL. So the map and the stool need no special treatment: skipping one bid leaves nothing, and nothing becomes NULL.

This works only inside the parentheses. A query that *starts* from the bids has no row at all for the stool, and drops it.

### "Second highest" has two meanings

For 60, 60, 20 the second *bid* is 60, and the second *amount* is 20. An auction needs the first meaning. A question such as "the second highest salary" usually needs the other one.

$$\text{second bid} = \text{sorted}[1], \qquad \text{second amount} = \max\,\{x : x < \max\}$$

## Explanation

What one often sees is `SELECT MAX(amount) … WHERE amount < (SELECT MAX(amount) …)`. It gives the second amount, 20 for the vase, and the seller loses 40. If you want the second amount, `SELECT DISTINCT amount … LIMIT 1 OFFSET 1` does it with the pattern used here. Ask which one is meant before you write.

`OFFSET 9` gives the tenth. The pattern does not change with the number, in contrast to the one with `MAX`.

With an index on `(lot_id, amount)`, the database goes straight to the end of the lot's bids and reads two entries for each lot, even if there are thousands of them. Without one, it searches and sorts all bids each time. Then a window function is better, which sorts once.

## Afterwards

<details>
<summary>What does a subquery in the SELECT give when it finds no row?</summary>

NULL. The row outside stays.

</details>

<details>
<summary>The values are 60, 60 and 20. What is the second highest?</summary>

It depends on the question. The second entry of the sorted list is 60, and the second largest different value is 20.

</details>
