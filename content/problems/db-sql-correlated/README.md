---
name: db-sql-correlated
title: Cheap for where it is
tags: [sql, subqueries]
difficulty: Intermediate
---

## Statement

A flat for 900 a month is a bargain at the harbor and expensive on the hill. To judge a rent, one compares it with the other rents *in the same district*, and not with the whole city.

Write a query that lists the flats whose rent is below the mean rent of their own district: `id`, `district` and `rent`.

### Example

```text output
+----+----------+------+
| id | district | rent |
+----+----------+------+
|  1 | Harbor   |  900 |
|  2 | Hill     |  500 |
+----+----------+------+
```

The means are 1,200 at the harbor, 600 on the hill and 650 at the station.

### Rules

- The flat itself counts in the mean of its district.
- A rent that is equal to the mean is not below it.
- The flats come in the order of their `id`.

### Hints

<details>
<summary>Hint 1: for one flat</summary>

How would you ask for flat 1 alone? The mean rent of the harbor is a small query with a `WHERE`. For flat 4, the same query is needed with another district.

</details>

<details>
<summary>Hint 2: looking out of the parentheses</summary>

The inner query can use a column of the row that the outer one is looking at. Both read the table `flats`, so the outer one needs a second name, and the inner one has to say which `district` it means.

</details>

## Theory

### A query that depends on the row outside

"The mean of all rents" is computed once. "The mean of the rents in *this* district" depends on the row that is being checked. A subquery that uses a column from outside is called *correlated*. Think of it as a function: for each flat, it gets the district and returns a mean.

### Which district is meant?

When a name inside the parentheses could mean two things, the nearest one wins. In

```sql
SELECT AVG(rent) FROM flats WHERE district = district
```

both sides are the column of the *inner* table. Every row agrees with itself, so the condition is always true, and the result is the mean of the whole city. There is no error. Flat 4 on the hill, with a rent of 700, would then count as cheap.

So give the outer table a name, and write it down: `f.district`.

## Explanation

With the outer name in place, the harbor is compared with the harbor. The station has a single flat, which is its own mean, so it is not below.

Read literally, the inner query runs once per flat, and with $n$ flats that is up to $n^2$ steps. An index on `district` helps. For a large table, one computes all means at once, one row per district, and joins them:

```sql
SELECT f.id, f.district, f.rent
FROM flats f
JOIN (SELECT district, AVG(rent) AS mean FROM flats GROUP BY district) m
  ON m.district = f.district
WHERE f.rent < m.mean
```

A window function says it more briefly still: `AVG(rent) OVER (PARTITION BY district)`.

## Afterwards

<details>
<summary>What is a correlated subquery?</summary>

One that uses a column of the row outside. Its result depends on this row, as if it were a function of it.

</details>

<details>
<summary>What does WHERE district = district do inside a subquery on the same table?</summary>

Nothing. Both names mean the inner table, so every row passes, except where the district is NULL. The outer table needs a name of its own.

</details>
