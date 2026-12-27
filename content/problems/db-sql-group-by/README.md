---
name: db-sql-group-by
title: One row for each city, and the ones who said nothing
tags: [sql, aggregation]
difficulty: Beginner
---

## Statement

After a ride, the passenger may give one to five stars. Most do not bother, and then `stars` is NULL. The question "which city has the best rides?" needs one row per city, and it needs to be honest about how many people have answered.

Write a query with one row for each city:

- `city`,
- `rides`: how many rides there were,
- `rated`: how many of them have stars,
- `stars`: the mean of the stars, rounded to two digits.

### Example

```text output
+-------+-------+-------+-------+
| city  | rides | rated | stars |
+-------+-------+-------+-------+
| Lima  |     3 |     3 |  4.67 |
| Oslo  |     4 |     1 |   5.0 |
| Quito |     1 |     0 |  NULL |
+-------+-------+-------+-------+
```

Oslo leads with 5.0, and a single passenger has said so.

### Rules

- The cities come in alphabetical order.
- A city in which nobody has given stars stays in the list, with 0 and NULL.
- `ROUND(x, 2)` rounds to two digits.

### Hints

<details>
<summary>Hint 1: one row for each …</summary>

`GROUP BY city` makes one group of all rows with the same city. Everything else in the `SELECT` has to be a single number for the group: a count, a mean.

</details>

<details>
<summary>Hint 2: two ways to count</summary>

`COUNT(*)` counts rows. What does `COUNT(stars)` count, if some of the stars are NULL?

</details>

## Theory

### What NULL does to a mean

NULL stands for "unknown". Aggregates skip it: `AVG(stars)` divides the sum of the known stars by the number of the *known* ones. For Oslo that is 5/1 and not 5/4.

Is this right? It is right for the question "how were the rated rides?". It is wrong if NULL has a meaning. If NULL stood for "0 euros tip", the mean tip would come out too high, and `AVG(COALESCE(tip, 0))` would be the right one. The database cannot know which case it is.

## Explanation

`COUNT(*)` counts rows and `COUNT(stars)` counts values that are not NULL. Showing both next to each other is a good habit: a mean without its number of values hides that Oslo's rests on one person.

Every column in the `SELECT` has to be either in the `GROUP BY` or inside an aggregate. SQLite does not enforce this and takes the value of some row of the group. PostgreSQL stops with an error, and that is the better behavior.

A mean of all means is not the mean of all: $(4.67 + 5)/2$ would count Oslo's one voter as much as Lima's three.

## Afterwards

<details>
<summary>What is the difference between COUNT(*) and COUNT(stars)?</summary>

The first counts rows, the second those in which `stars` is not NULL.

</details>

<details>
<summary>By what does AVG divide when some values are NULL?</summary>

By the number of known values. The unknown ones count neither above nor below the line.

</details>
