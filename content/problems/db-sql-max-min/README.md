---
name: db-sql-max-min
title: The coldest day was a broken sensor
tags: [sql, aggregation, data-cleaning]
difficulty: Intermediate
---

## Statement

Weather stations send their temperatures once a day. When a sensor is broken, its station still has to send something, and somebody decided long ago that it sends -999. Nobody told the one who writes the report, and so the report says that it was minus 999 degrees in the north.

Write a query with one row for each station: `station`, its `coldest` and its `warmest` temperature, and the `swing` between the two.

### Example

```text output
+---------+---------+---------+-------+
| station | coldest | warmest | swing |
+---------+---------+---------+-------+
| Coast   |     6.0 |    11.5 |   5.5 |
| Hill    |    NULL |    NULL |  NULL |
| North   |    -3.5 |     4.0 |   7.5 |
+---------+---------+---------+-------+
```

The hill station has never sent a real temperature. It is still one of the stations.

### Rules

- -999 stands for "no value". Every other number is a real temperature, also a negative one.
- A station without a single real value stays in the list, with NULL in the three other columns.
- The stations come in alphabetical order.

### Hints

<details>
<summary>Hint 1: which rows, or which values?</summary>

`WHERE celsius <> -999` removes the wrong values. What does it do to the hill station, which has nothing else?

</details>

<details>
<summary>Hint 2: say it in the language of SQL</summary>

SQL has a mark of its own for "no value", and `MIN` and `MAX` skip it. `NULLIF(x, y)` gives `x`, or NULL if the two are equal.

</details>

## Theory

### The most extreme value is often an error

A mean of a hundred values moves a little when one of them is wrong. A minimum *is* the wrong value. Of all the numbers in a table, `MIN` and `MAX` pick the ones that are furthest from everything else, and mistakes live out there: -999, 0 for "unknown", 9999, the year 1970, an age of 150.

This also makes them useful. The first thing to look at in a new table is the smallest and the largest value of each column. If a mark such as -999 is in use, it shows up at once.

## Explanation

`NULLIF` translates the mark of the sensor into the mark of SQL, and after that all aggregates do the right thing by themselves. For the hill station, there is no value left, and the smallest of no values is NULL. So is the difference.

With the `WHERE`, the hill station disappears from the report. Whoever reads it does not learn that a sensor needs a repair, and that is the most useful line in it.

The clean way is to do the translation once, when the data come in, or in a view that everyone reads from. As long as it is left to each query, one of them will forget it.

`MIN` and `MAX` also work on texts, in dictionary order, and on dates. The first and the last day of a table are the quickest test of whether something is missing.

## Afterwards

<details>
<summary>What do MIN and MAX do with NULL, and what do they give for a group with nothing else?</summary>

They skip it. If no value is left, the result is NULL.

</details>

<details>
<summary>What does NULLIF(x, -999) do?</summary>

It gives NULL if `x` is -999, and `x` otherwise. It turns a mark for "no value" into a real NULL.

</details>

<details>
<summary>Why do you look at the minimum and the maximum of a new column first?</summary>

Errors and marks for missing values usually lie outside the normal range, so they are found there.

</details>
