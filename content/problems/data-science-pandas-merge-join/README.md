---
name: data-science-pandas-merge-join
title: The join that makes money out of nothing
tags: [tables, data-cleaning]
difficulty: Intermediate
---

## Statement

A table of orders is joined with a table of payments, and the sum of all orders is suddenly 30 % higher. Nobody has made an error in the arithmetic. An order that was paid in two rates has two rows in the payments, so the join repeats it, and its amount counts twice. A join never warns about this unless you ask.

Write `left_join(left, right, once=False)` for two lists of keys. It returns two integer arrays `(i, j)`: row `i[n]` of the left table and row `j[n]` of the right one belong together in row `n` of the result.

- For each left row, in order, there is one result row for *each* right row with the same key, in the order of the right table.
- A left row without a partner stays, with `j = -1`.
- With `once=True`, a key that stands in `right` more than once is an error, because then the join could repeat rows.

### Example

Order 7 was paid in two rates, and order 9 not at all.

```python
orders, amount = [7, 8, 9], np.array([50.0, 20.0, 10.0])
payments = [8, 7, 7]
i, j = left_join(orders, payments)
print(i, j)
print(amount.sum(), amount[i].sum())
```

```text output
[0 0 1 2] [ 1  2  0 -1]
80.0 130.0
```

### Rules

- Every list is read once. Do not search the right table again for each left row.
- With `once=True`, raise a `ValueError` whose text names a repeated key, whether the left table asks for this key or not.
- `left` may repeat its keys. That is normal, and never an error.
- The keys can be anything that fits into a dictionary.

### Hints

<details>
<summary>Hint 1: prepare the right table</summary>

Which question does each left row ask? "Where in the right table is my key?" A dictionary answers it at once. What do you have to store for a key that occurs several times?

</details>

<details>
<summary>Hint 2: no partner</summary>

`rows.get(key, [-1])` gives a list in every case. Then one loop handles both.

</details>

## Theory

### How many rows come out?

A left row with the key $k$ appears as often as $k$ stands in the right table, at least once:

$$\text{rows} = \sum_{\text{left rows}} \max(1,\ \text{count of its key on the right})$$

So a left join has at least as many rows as the left table, and exactly as many if no key that is asked for repeats on the right. If keys repeat on both sides, it can explode: 1,000 rows on each side, all with an empty key, give a million.

### Why the number of rows can look right

An *inner* join drops left rows without a partner and repeats others. In the example, it would give 3 rows out of 3 orders: one is lost and one is doubled. Whoever only counts the rows sees nothing.

## Explanation

The solution first builds a table from each key to its rows on the right, and then asks it once per left row. Databases call this a *hash join*. It takes about as many steps as there are rows in both tables and in the result.

What to do about the doubled amounts? Bring the right table to one row per key *before* the join: add up the payments of each order, then join. In pandas, `merge(..., validate="many_to_one")` is the same as `once=True` here. It costs nothing worth mentioning, and belongs into every join where you expect one partner.

pandas marks a missing partner with `NaN` in the columns of the right table. That turns integers into floats.

## Afterwards

<details>
<summary>After a join, the sum of a column is too large. What has happened?</summary>

A key stands several times in the other table, so rows were repeated, and their amounts count more than once. Bring the other table to one row per key first.

</details>

<details>
<summary>A join gives as many rows as the left table had. Is all well?</summary>

Not necessarily. An inner join may have lost some rows and repeated others. Check that the keys of the right table are unique, and how many found no partner.

</details>
