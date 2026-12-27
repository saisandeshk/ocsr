---
name: db-sql-avg
title: A row that stands for many
tags: [sql, aggregation]
difficulty: Intermediate
---

## Statement

A canteen lets its guests rate the dishes with one to five stars. The table does not hold every single vote. It holds a summary: how many votes each number of stars has got. That is small and practical, and it turns `AVG(stars)` into nonsense: the function sees one row for "5 stars" and does not know that eight people stand behind it.

Write a query with one row for each dish: `dish`, the number of all its votes as `votes`, and the mean number of stars *per vote* as `stars`, rounded to two digits.

$$\text{stars} = \frac{\sum_i s_i\, n_i}{\sum_i n_i}$$

Here $s_i$ is the number of stars of a row, and $n_i$ how often it was given.

### Example

```text output
+-------+-------+-------+
| dish  | votes | stars |
+-------+-------+-------+
| Pizza |     8 |   2.5 |
| Salad |     3 |   4.0 |
| Soup  |    10 |   4.5 |
| Stew  |     0 |  NULL |
+-------+-------+-------+
```

### Rules

- For each dish, a number of stars has at most one row. Numbers that nobody gave may be missing, or have 0 votes.
- A dish without a single vote has 0 votes and NULL stars.
- The dishes come in alphabetical order.

### Hints

<details>
<summary>Hint 1: unfold it on paper</summary>

The soup has 8 votes with 5 stars, one with 4 and one with 1. Write all ten numbers next to each other. How do you get their sum without writing them all down?

</details>

<details>
<summary>Hint 2: whole numbers</summary>

The soup should have 4.5. If 4.0 comes out, look at the types of the two sides of your [division](db-sql-select-columns).

</details>

## Theory

### A mean needs weights

`AVG` divides by the number of *rows*. That is right as long as each row is one of the things you are asking about. Here a row is a pile of votes, and the piles have different heights. For the soup, `AVG(stars)` gives $(5 + 4 + 1)/3 = 3.33$, as if the one who hated it counted as much as the eight who loved it.

The weighted mean gives each row as much say as there are votes behind it. It is the ordinary mean of the unfolded list, computed without unfolding it.

The same trap waits wherever a table is already a summary: mean waiting times per hour, prices per region, shares per class. One cannot average means without knowing how many values stand behind each.

## Explanation

Two sums, and then one division. `1.0 *` makes the upper sum a decimal number. Without it, 45 / 10 gives 4.

For the stew, both sums are 0. In SQLite, 0 / 0 is NULL, which is what the page asks for. PostgreSQL stops with "division by zero", and one writes `/ NULLIF(SUM(votes), 0)`: `NULLIF(a, b)` gives NULL if both are equal, and a division by NULL is NULL.

Rounding comes last. Whoever rounds the parts first adds up the errors.

## Afterwards

<details>
<summary>When is AVG wrong for a column of numbers?</summary>

When the rows stand for different numbers of things. Then the mean needs weights: the sum of value times count, divided by the sum of the counts.

</details>

<details>
<summary>What does NULLIF(x, 0) do below the line of a division?</summary>

It turns 0 into NULL, so that the result is NULL instead of an error.

</details>
