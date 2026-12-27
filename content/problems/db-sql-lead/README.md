---
name: db-sql-lead
title: The invoice numbers that are missing
tags: [sql, window-functions]
difficulty: Intermediate
---

## Statement

Invoices are numbered without gaps, and the tax office likes it that way. If 6 is followed by 9, two invoices are missing, and somebody has to explain where they are. The table shows only the numbers that exist. A gap becomes visible when each number is put next to the *following* one.

There are two series, and each has its own numbers. Write a query with one row for each gap: the `series`, the first missing number as `from_no`, and the last one as `to_no`.

### Example

```text output
+--------+---------+-------+
| series | from_no | to_no |
+--------+---------+-------+
| A      |       3 |     4 |
| A      |       7 |     8 |
| B      |     103 |   103 |
+--------+---------+-------+
```

### Rules

- A series begins with its smallest number and ends with its largest. Nothing is missing before or after that.
- If a single number is missing, `from_no` and `to_no` are the same.
- No number occurs twice in a series. The rows were entered in any order.
- The gaps are sorted by `series`, and then by `from_no`.

### Hints

<details>
<summary>Hint 1: a look at the row after</summary>

`LEAD(number) OVER (…)` gives the value of the following row. Next to 2 stands 5. Which numbers are missing between them, written with 2 and 5?

</details>

<details>
<summary>Hint 2: after the last number of A</summary>

What follows on 9, the last number of series A? If your answer is 101, the window does not know about the series.

</details>

<details>
<summary>Hint 3: only where there is a gap</summary>

The following number has to be known before you can ask whether there is a gap. `WHERE` comes too early for that, so the window function goes into an inner query.

</details>

## Theory

### A gap lies between two rows

If $a$ and $b$ are two numbers that follow each other in the sorted list, the missing ones between them are

$$a + 1,\ a + 2,\ \dots,\ b - 1$$

There are $b - a - 1$ of them, and none if $b = a + 1$. So one row of the table, together with its successor, describes a whole gap, however long it is. A list of all numbers that should exist is not needed.

### The last row

For the last number of a series, `LEAD` gives NULL. The comparison with it is unknown, and `WHERE` drops the row. Here this is right: nothing is missing after the end.

## Explanation

The same query finds holes in any sequence: a sensor that was silent for more than five minutes, a day without a backup, a pause between two clicks that is long enough to be called a new visit. Instead of `> number + 1` stands the longest step that is still normal.

`LAG` does it as well, from the other side: each number looks back, and the gap reaches from the previous one plus 1 to itself minus 1.

Without `PARTITION BY`, the query reports that series A lacks the numbers from 10 to 100. The error looks like a large discovery.

Numbers from a database sequence always have gaps: PostgreSQL hands out a number and does not take it back if the transaction fails. Who needs numbers without gaps cannot use them, and has to pay with a lock.

## Afterwards

<details>
<summary>What does LEAD give for the last row of a partition?</summary>

NULL, unless you name another value as its third argument.

</details>

<details>
<summary>How do you find gaps in a column of numbers?</summary>

Put the following value next to each number with `LEAD`, and keep the rows in which it is larger than the number plus 1.

</details>
