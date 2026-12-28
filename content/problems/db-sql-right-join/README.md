---
name: db-sql-right-join
title: Two lists that should agree
tags: [sql, joins, null]
difficulty: Intermediate
---

## Statement

At the end of the month, you compare your own list of transfers with the one from the bank. Both have a reference and an amount in cents. Most lines agree. What you need are the others: amounts that differ, transfers that only you know, and transfers that only the bank knows.

Write a query that lists every reference on which the two tables `own` and `bank` do not agree: `ref`, your amount as `own_cents`, and the one of the bank as `bank_cents`. Where one of the lists does not have the reference, its amount is NULL.

### Example

```text output
+-----+-----------+------------+
| ref | own_cents | bank_cents |
+-----+-----------+------------+
| R2  |      1200 |       2100 |
| R3  |       800 |       NULL |
| R4  |      NULL |        650 |
+-----+-----------+------------+
```

### Rules

- References on which both lists agree do not appear.
- `ref` is never NULL.
- The rows come in the order of the references. In each list, a reference appears at most once.

### Hints

<details>
<summary>Hint 1: which join keeps both sides?</summary>

`JOIN` keeps neither, `LEFT JOIN` keeps the table on the left, and `RIGHT JOIN` the one on the right. There is a fourth one.

</details>

<details>
<summary>Hint 2: whose reference?</summary>

R4 is only on the bank's list. What stands in `own.ref` for this row? `COALESCE(a, b)` takes the first of the two that is not NULL.

</details>

<details>
<summary>Hint 3: 800 against nothing</summary>

Is `800 <> NULL` true? The [guests who had not answered](db-sql-is-null) had the same trouble.

</details>

## Theory

### The four joins

For each row of either table there are two cases: it has a partner, or it has none. The joins differ only in what they do with those that have none.

| | only in the left table | only in the right table |
| --- | --- | --- |
| `JOIN` | dropped | dropped |
| `LEFT JOIN` | kept | dropped |
| `RIGHT JOIN` | dropped | kept |
| `FULL JOIN` | kept | kept |

A `RIGHT JOIN` is a `LEFT JOIN` with the tables exchanged. Most people write only the left one, because a query then reads from the top: "all of these, and what belongs to them". A `FULL JOIN` cannot be replaced by turning it around. It is the one for comparing two lists that have equal rights.

## Explanation

The condition has to be true in three cases: the amounts differ, mine is missing, theirs is missing. With `<>`, only the first is found. The missing transfers were the reason for the whole comparison, and they would be dropped without a word. `IS DISTINCT FROM` treats NULL as a value of its own, so 800 and NULL are different.

It is worth having this query at hand. Two versions of a table, before and after a change to a program, should be the same: a `FULL JOIN` over the key shows each row that is new, gone or changed.

SQLite has `RIGHT JOIN` and `FULL JOIN` since version 3.39, from 2022. MySQL still has no `FULL JOIN`. There, one glues a `LEFT JOIN` and the unmatched rows of the other side together with `UNION ALL`.

## Afterwards

<details>
<summary>Which join shows the rows without a partner from both tables?</summary>

`FULL JOIN`. The columns of the side that is missing are NULL.

</details>

<details>
<summary>After a FULL JOIN, why is a.amount &lt;&gt; b.amount not enough to find all differences?</summary>

Where one side is missing, its amount is NULL, and the comparison is unknown. These rows would be dropped. `IS DISTINCT FROM` finds them.

</details>
