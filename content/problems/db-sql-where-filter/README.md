---
name: db-sql-where-filter
title: Nine is not more than ten
tags: [sql, data-types]
difficulty: Beginner
---

## Statement

A parcel service has loaded its parcels from a file. The one who made the table did not look closely, and so the column `weight` holds *texts*: `'9'`, `'12.5'`. They look like numbers in every list.

A parcel of 10 kg or more needs two people. Write a query that finds these parcels: the number of the parcel as `parcel`, and its `weight` as it stands in the table.

### Example

```text output
+--------+--------+
| parcel | weight |
+--------+--------+
|      2 | 12.5   |
|      3 | 10     |
|      5 | 100    |
+--------+--------+
```

### Rules

- The weights are in kilograms. Every text is a number, written with a point if it is not a whole one.
- 10 kg is enough for two people.
- The parcels come in the order of their numbers.
- `weight` stays a text in the result.

### Hints

<details>
<summary>Hint 1: which row is wrong?</summary>

Try `WHERE weight >= 10`. A parcel comes along that one person could carry. In which order do `'9'`, `'10'` and `'100'` stand in a dictionary?

</details>

<details>
<summary>Hint 2: a number for the comparison</summary>

`CAST(x AS REAL)` makes a number from a text. It is needed for the comparison only, and not for what is shown.

</details>

## Theory

### How texts are compared

Texts are compared character by character, from the left, like words in a dictionary. The first difference decides. `'9'` against `'10'`: the 9 comes after the 1, so `'9'` is larger, and the 0 is never looked at. The length does not matter.

`>=` does not know what you mean. It looks at the types of its two sides. If one is a text and the other a number, somebody has to give in. In SQLite, the type of the *column* wins: the 10 in the query becomes `'10'`, and dictionary order is used.

## Explanation

`WHERE weight >= 10` returns 9 and 7.5 as heavy parcels. There is no error, and if the table happened to hold only weights between 10 and 99, no wrong row either. The mistake comes to light with the first parcel that has a digit more or less.

PostgreSQL stops with "operator does not exist: text >= integer". It is the better answer. But `weight >= '10'` runs there as well, and is wrong in the same way.

The cure is the right type in the table: `weight REAL`. Then the sum, the order and the comparison are right everywhere, and an entry such as `'12,5'` can be refused when it comes in. `CAST` in SQLite takes what it can read from the left and makes 12.0 of it. PostgreSQL gives an error.

Dates as texts are the exception that works: in `2026-03-09`, the year stands first and every part has a fixed length, so dictionary order is the order in time.

## Afterwards

<details>
<summary>Why is '9' larger than '10' when both are texts?</summary>

Texts are compared character by character from the left, and 9 comes after 1. What follows does not matter any more.

</details>

<details>
<summary>A sorted list goes 1, 10, 100, 2, 20. What is wrong?</summary>

The numbers are stored as texts and sorted like words. The column needs a type for numbers, or a `CAST` in the query.

</details>
