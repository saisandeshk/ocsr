---
name: db-sql-join
title: Names instead of numbers
tags: [sql, joins]
difficulty: Beginner
---

## Statement

A table of taxi rides does not say "Airport". It says 3, and a second table says that zone 3 is the airport. A name is stored once, and all rides point to it. To read the rides, you put both tables together again.

Write a query that lists each ride with the name of the zone in which it began: the number of the ride, the name of the zone, and the fare. Rides whose zone is not in the table of zones are left out.

### Example

For the tables below, the result is

```text output
+------+----------+------+
| ride | zone     | fare |
+------+----------+------+
|    1 | Airport  | 52.0 |
|    2 | Harbor   |  9.5 |
|    4 | Airport  | 48.0 |
|    6 | Old town |  7.0 |
+------+----------+------+
```

### Rules

- The columns are called `ride`, `zone` and `fare`, in this order.
- The rides come in the order of their numbers.
- The table of zones may list a zone in which no ride began. It does not appear.

### Hints

<details>
<summary>Hint 1: which columns belong together?</summary>

One column in `rides` holds the same numbers as one column in `zones`. Which two?

</details>

<details>
<summary>Hint 2: two columns with the same name</summary>

Both tables have an `id`. `rides.id` says which one you mean. With short names, as in `FROM rides r JOIN zones z ON …`, it becomes `r.id`.

</details>

## Theory

### What a join does

Think of every ride next to every zone, all possible pairs. `ON` says which pairs stay: those whose zone number is the zone's own number. That is the meaning. The database takes a faster way, for instance a table from each zone number to its row.

From this meaning, three things follow:

- A ride without a matching zone is in no pair that stays, so it disappears. No error, no warning.
- A zone without a ride disappears as well.
- If the number of a zone stood twice in `zones`, each of its rides would come out twice.

## Explanation

`r.zone_id = z.id` connects the two tables, and `AS` gives the columns the names that were asked for. Without `ORDER BY`, the order of the rows is left to the database, and may change from one day to the next, even if it looks sorted today.

Before you trust a join, count. How many rides are there before, and how many after? Here it is 6 and 4, so two rides are lost: one points to a zone that nobody knows, and one has no zone at all. If they should stay, [a left join](db-sql-left-join) keeps them.

## Afterwards

<details>
<summary>What happens in an inner join to a row that has no partner in the other table?</summary>

It disappears from the result, without a warning. That is why one counts the rows before and after.

</details>

<details>
<summary>Why are names of zones kept in a table of their own and not in each ride?</summary>

A name is then stored once. If it changes, one row is changed, and no ride can have it misspelled.

</details>
