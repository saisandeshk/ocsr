---
name: db-sql-count
title: An empty shelter does not hold one animal
tags: [sql, aggregation, joins]
difficulty: Intermediate
---

## Statement

An association runs several animal shelters. New animals should go where there are the fewest, so you need the number of animals in each shelter. The shelter that opened yesterday has none yet, and it is the one you are looking for. A quick query either forgets it or says that it holds one animal.

Write a query with one row for each shelter: `shelter` and `animals`, the number of animals in it.

### Example

```text output
+-----------+---------+
| shelter   | animals |
+-----------+---------+
| Lakeside  |       0 |
| Forest    |       1 |
| Hilltop   |       2 |
| Riverside |       3 |
+-----------+---------+
```

### Rules

- A shelter without animals has the number 0.
- The fewest come first. Shelters with the same number come in alphabetical order.

### Hints

<details>
<summary>Hint 1: the shelter has to stay</summary>

An ordinary join drops a shelter without animals. Which join keeps it?

</details>

<details>
<summary>Hint 2: what is in the row that was kept?</summary>

Run the join without `GROUP BY` and look at the row for Lakeside. It is one row. What stands in the columns of the animal?

</details>

<details>
<summary>Hint 3: two ways to count</summary>

`COUNT(*)` counts rows. `COUNT(x)` counts the rows in which `x` is not NULL.

</details>

## Theory

### One row for nobody

A `LEFT JOIN` cannot show a shelter without giving it a row. So the result has one row for Lakeside, with the name of the shelter on the left and NULL in all columns of the animal.

| shelter | animal |
| --- | --- |
| Hilltop | Mimi |
| Hilltop | Rex |
| Lakeside | NULL |

After grouping, Hilltop has two rows and Lakeside has one. `COUNT(*)` counts them faithfully: 2 and 1. The question was about animals, though, and not about rows. The number of a real animal is never NULL, so `COUNT(a.id)` counts 2 and 0.

## Explanation

Count a column of the *right* table that can never be empty in a real row. Its primary key is the safe choice. With `COUNT(a.name)`, the animals that have no name yet would be missing from the number.

The mistake shows only for groups of size 0. All other numbers are right, and nobody recounts a shelter that is said to have one animal.

The same thing happens in every report of the form "for each customer, the number of orders", as soon as somebody replaces `JOIN` by `LEFT JOIN` to keep the customers without any.

The other way is a subquery in the `SELECT`: `(SELECT COUNT(*) FROM animals WHERE shelter_id = s.id)`. There is no kept row in it, so `COUNT(*)` is right there. A count of nothing is 0, in contrast to a sum of nothing, which is NULL.

## Afterwards

<details>
<summary>Why does COUNT(*) give 1 for a group without partners after a LEFT JOIN?</summary>

The join keeps the row of the left table and fills the rest with NULL. That is one row, and `COUNT(*)` counts rows.

</details>

<details>
<summary>Which column do you count after a LEFT JOIN?</summary>

The primary key of the right table. It is NULL only where there was no partner.

</details>
