---
name: db-sql-select-all
title: Every column, and one more
tags: [sql]
difficulty: Beginner
---

## Statement

A new table lies in front of you, and you want to see what is in it. For this, SQL has the star: *all columns, whatever they are called*. Often you want to see something next to them that the table does not hold but that follows from it.

The table `plots` lists the plots of a community garden, with their length and their width in meters. Write a query that shows all columns of all plots, and at the right end one more: `area`, the length times the width.

### Example

```text output
+----+----------+--------+-------+------+
| id | crop     | length | width | area |
+----+----------+--------+-------+------+
|  1 | Beans    |      6 |     4 |   24 |
|  2 | Potatoes |     12 |     5 |   60 |
|  3 | Herbs    |      2 |     3 |    6 |
|  4 | Potatoes |     12 |     5 |   60 |
+----+----------+--------+-------+------+
```

### Rules

- The table will get new columns, such as the name of the gardener. They have to appear without a change to the query, to the left of `area`.
- The plots come in the order of their `id`.

### Hints

<details>
<summary>Hint 1: what may stand in a SELECT?</summary>

A list, separated by commas. Each entry can be a column, a calculation, or the star, which stands for all columns of the table.

</details>

<details>
<summary>Hint 2: a name for the calculation</summary>

`length * width` is a calculation, and the star is a list. Between two columns, `*` means "times". After the calculation, `AS` gives it a name.

</details>

## Explanation

The star is replaced by the columns that the table has at the moment when the query runs. So the query shows the gardener's name on the day when somebody adds the column.

That is what you want while you look around, and it is what you do not want inside a program. A program that expects `area` in fifth place gets something else there one morning. It also reads everything, even the column with the large pictures that it never uses. The [next problem](db-sql-select-columns) names its columns.

Rows 2 and 4 look the same apart from their number. Without `id`, they would come out as two equal rows, and that is right: a table in SQL is a collection in which equal rows may stand more than once.

Oracle does not accept a lone star next to other columns and wants `plots.*`. This form works everywhere, and with several tables it says whose columns are meant.

## Afterwards

<details>
<summary>What does the star in SELECT * stand for, and when is this decided?</summary>

For all columns of the table, in their order, as they are when the query runs. A column that is added later appears by itself.

</details>

<details>
<summary>Why do programs name their columns instead of using the star?</summary>

So that a change to the table does not change what they get. They also read only what they need.

</details>
