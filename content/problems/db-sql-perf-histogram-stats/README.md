---
name: db-sql-perf-histogram-stats
title: Four boxes with the same number of rows (histogram)
tags: [sql, statistics, window-functions]
difficulty: Intermediate
---

## Statement

How many flats cost less than 650? A database that wants to estimate this without counting keeps a *histogram*: it sorts the values, cuts them into boxes, and remembers only the borders. One could make all boxes equally wide, 480 to 1,410, 1,410 to 2,340 and so on. But one flat for 4,200 is enough, and nine of ten land in the first box. So databases make the boxes equally *full* instead.

Write a query that cuts the flats into 4 boxes, the cheapest ones in box 1. It has one row for each box: `box` (1 to 4), `lowest` and `highest` (the rents at its two ends), and `flats` (how many are in it), in the order of the boxes.

### Example

```text output
+-----+--------+---------+-------+
| box | lowest | highest | flats |
+-----+--------+---------+-------+
|   1 |    480 |     560 |     3 |
|   2 |    590 |     640 |     3 |
|   3 |    700 |     780 |     2 |
|   4 |    950 |    4200 |     2 |
+-----+--------+---------+-------+
```

### Rules

- The boxes differ by at most one flat. If the number cannot be divided by 4, the first boxes get one more.
- Flats with the same rent may land in two neighboring boxes.
- If there are fewer than 4 flats, there are fewer boxes, with one flat each.

### Hints

<details>
<summary>Hint 1: a window function for it</summary>

`NTILE(4) OVER (ORDER BY …)` goes through the rows in this order and gives each one the number of its box. Look at its result for each flat first.

</details>

<details>
<summary>Hint 2: one row per box</summary>

The number of the box is made in an inner query. The outer one groups by it.

</details>

## Theory

### How the boxes are used

Take `rent < 740`. Boxes 1 and 2 lie completely below, so they count in full, with 3 flats each. Box 4 begins above and counts nothing. Only box 3, from 700 to 780, is cut. For it, the database assumes that the values are spread evenly:

$$2 \cdot \frac{740 - 700}{780 - 700} = 1$$

The estimate is 3 + 3 + 1 = 7 flats, and 7 is right here.

### Why equally full is better

Only the box in which the border lies has to be guessed. The error can never be larger than what is in this box. With equally full boxes, that is a quarter of the table, whatever the values look like. PostgreSQL makes 100 boxes, so it is one percent.

With equally wide boxes, there is no such promise. The box from 480 to 1,410 has nine of the ten flats. For `rent < 600`, the estimate would be $9 \cdot \frac{120}{930} \approx 1.2$, and 4 is right. The numbers that a real table is full of, such as prices, incomes and sizes of files, are nearly all of this kind: many small ones and a few very large ones.

## Explanation

`NTILE` deals out the rows and pays no attention to the values. That is why equal rents can be separated. If a value fills several boxes, their `lowest` and `highest` are the same, and this shows how frequent it is. PostgreSQL goes another way there. It first takes out the most frequent values and stores each with its share. Only the rest goes into the histogram.

`NTILE` without `ORDER BY` in the window would fill the boxes with any rows. Every box would then reach from cheap to expensive, and the result would be worth nothing. PostgreSQL shows its borders in the column `histogram_bounds` of `pg_stats`.

What a histogram cannot see is how two columns belong together. If `city = 'Paris'` is true for a tenth and `country = 'France'` for a fifth, the database assumes a fiftieth for both, although every flat in Paris is in France. This is one of the most frequent reasons for a bad plan.

## Afterwards

<details>
<summary>Why do databases use boxes with equally many rows and not equally wide ones?</summary>

The error of an estimate is at most the content of one box. With equally full boxes, this is limited, whatever the values are.

</details>

<details>
<summary>What does NTILE(4) do?</summary>

It goes through the sorted rows and gives the first quarter the number 1, the second one 2, and so on. The first groups get one more if the number cannot be divided.

</details>

<details>
<summary>Why is an estimate for two conditions often much too small?</summary>

The database multiplies the two shares, as if the columns had nothing to do with each other.

</details>
