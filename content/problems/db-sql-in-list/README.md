---
name: db-sql-in-list
title: Three broken seats
tags: [sql, sets]
difficulty: Intermediate
---

## Statement

Three seats of a theater are broken: seat 4 in block A, seat 9 in block B and seat 1 in block C. Whoever has a ticket for one of them must be called before the evening. A list of allowed values is what `IN` is made for. But here, each entry of the list is a *pair*.

Write a query that finds the guests who have to move: `guest`, `block` and `seat`.

### Example

```text output
+--------+-------+------+
| guest  | block | seat |
+--------+-------+------+
| Moreau | A     |    4 |
| Novak  | B     |    9 |
| Okafor | C     |    1 |
+--------+-------+------+
```

### Rules

- The three seats are fixed. They stand in the query.
- The guests come in the order of the blocks. No two tickets are for the same seat.

### Hints

<details>
<summary>Hint 1: who should not be called?</summary>

Try `block IN ('A', 'B', 'C') AND seat IN (4, 9, 1)`. Six guests are found. Why is the one on seat A 9 among them?

</details>

<details>
<summary>Hint 2: both at once</summary>

The two values have to match in the *same* entry of the list. You can write this with `AND` and `OR`, one pair of conditions for each seat.

</details>

<details>
<summary>Hint 3: pairs in SQL</summary>

`(block, seat)` in parentheses is a pair, and it can be compared as a whole. SQLite wants the list on the right in the form `IN (VALUES ('A', 4), …)`.

</details>

## Theory

### Two lists make a grid

Two conditions with `IN`, joined by `AND`, are checked separately. The first says "one of these blocks", the second "one of these seats". Together they allow every combination: 3 blocks times 3 seats are 9 places, and only 3 of them are broken.

The information *which seat belongs to which block* has been lost, because it stands in neither of the two lists. A list of pairs keeps it.

## Explanation

The comparison of whole pairs says what is meant, and it stays short with thirty broken seats. PostgreSQL takes `IN (('A', 4), ('B', 9), ('C', 1))` as well as the form with `VALUES`. SQLite knows only the second. Written out, it is

```sql
WHERE (block = 'A' AND seat = 4)
   OR (block = 'B' AND seat = 9)
   OR (block = 'C' AND seat = 1)
```

Do not glue the two together, as in `block || seat IN ('A4', …)`. It works here. But block `A1` with seat `2` and block `A` with seat `12` give the same text.

If the broken seats stood in a table of their own, a [join](db-sql-join) on both columns would do it. The mistake would be the same: join on the block alone, and everyone in the block is called.

## Afterwards

<details>
<summary>What is wrong with block IN ('A', 'B') AND seat IN (4, 9), if A 4 and B 9 are wanted?</summary>

It also finds A 9 and B 4. Each condition is checked on its own, so every combination passes.

</details>

<details>
<summary>How do you compare two columns with a list of pairs?</summary>

As a pair: `(block, seat) IN (VALUES ('A', 4), ('B', 9))`. Or with one `AND` for each pair, joined by `OR`.

</details>
