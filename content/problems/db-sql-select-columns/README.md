---
name: db-sql-select-columns
title: The price list on the wall
tags: [sql, data-types]
difficulty: Beginner
---

## Statement

A coffee bar keeps its drinks in a table: the price in cents, what a cup costs the bar itself, and the size in milliliters. The guests get a list on the wall. It shows euros and liters, and the costs are none of their business.

Write a query with three columns:

- `drink`: the name,
- `price`: the price in euros, such as 3.5 for 350 cents,
- `liters`: the size in liters, such as 0.25 for 250 milliliters.

### Example

```text output
+------------+-------+--------+
| drink      | price | liters |
+------------+-------+--------+
| Espresso   |   1.9 |   0.04 |
| Flat white |   3.5 |   0.16 |
| Iced tea   |   4.0 |   0.33 |
| Water      |   0.5 |    0.2 |
+------------+-------+--------+
```

### Rules

- The drinks come in alphabetical order.
- `price` is the number of cents divided by 100, and `liters` the number of milliliters divided by 1,000. Nothing is rounded.
- All amounts in the table are whole numbers.

### Hints

<details>
<summary>Hint 1: a new name</summary>

`name AS drink` shows a column under another name. A calculation gets its name in the same way.

</details>

<details>
<summary>Hint 2: why is everything so cheap?</summary>

`350 / 100` gives 3 and not 3.5. What do you get for `350 / 100.0`?

</details>

## Theory

### Whole numbers stay whole

If both sides of a division are integers, SQL gives an integer and throws the rest away. 350 / 100 is 3, 50 / 100 is 0, and 330 / 1000 is 0 as well. As soon as one side is a decimal number, the result is one too. This is so in SQLite, in PostgreSQL and in SQL Server. MySQL gives 3.5.

It matters where the decimal number comes in. In `cents / 100 * 1.0`, the rest is lost before the 1.0 arrives.

## Explanation

The mistake is a quiet one. A list with the prices 1, 3, 4 and 0 looks like a list of prices. Only the free water gives it away.

There is a second quiet mistake in this kind of query. If one forgets a comma and writes `SELECT name price FROM drinks`, there is no error. SQL reads `name AS price`, since `AS` may be left out, and shows the names under the title "price".

Money is stored in cents here, and that is a good habit: whole numbers add up exactly, while 0.1 + 0.2 is not quite 0.3 with floats. One divides at the end, for the display. PostgreSQL also has the type `numeric`, which counts in decimals and stays exact.

## Afterwards

<details>
<summary>What does 50 / 100 give in SQL, and how do you get 0.5?</summary>

0, since both are integers and the rest is thrown away. Write one of them as a decimal number: `50 / 100.0`.

</details>

<details>
<summary>What happens if you forget the comma between two columns in a SELECT?</summary>

The second name is taken as a new name for the first column. There is no error, and one column is missing.

</details>
