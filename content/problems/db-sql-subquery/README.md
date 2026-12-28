---
name: db-sql-subquery
title: Which Kim?
tags: [sql, subqueries]
difficulty: Beginner
---

## Statement

A father calls the sports club. His daughter has forgotten her jacket, and all he knows is that she plays in the same team as Kim. To help him, you look up the team of Kim, and then everyone in it. In SQL, the first question can stand inside the second one, in parentheses.

Write a query that lists all players who are in a team in which somebody called Kim plays: `team` and `player`.

### Example

```text output
+-------+--------+
| team  | player |
+-------+--------+
| Bears | Kim    |
| Bears | Lea    |
| Foxes | Kim    |
| Foxes | Max    |
| Foxes | Ole    |
+-------+--------+
```

### Rules

- The club may have several players called Kim, in different teams or in the same one.
- Kim stands in the list as well. Every player has one row: two people of the same name in the same team are two rows, and nobody else appears twice.
- The rows are sorted by `team`, and then by `player`.

### Hints

<details>
<summary>Hint 1: the inner question alone</summary>

Write the query that gives the team of Kim, and run it. How many rows do you get?

</details>

<details>
<summary>Hint 2: equal to a list</summary>

`team = (…)` compares with one value. What do you write if there may be several?

</details>

## Theory

### One value or a list

A query in parentheses can stand where a value is expected, and then it has to give *one value*: one row with one column. "Larger than the mean" works like this, since there is one mean.

It can also stand behind `IN`, and then it gives a list, with as many rows as it likes, or none at all.

Which of the two it is does not depend on the data of today, but on the question: can there ever be two? The mean of a table, the price of the product number 17, the newest day: never. A name can always occur twice.

## Explanation

`team = (SELECT team FROM players WHERE name = 'Kim')` runs in SQLite. It takes the first row that comes along, and forgets the rest. The father hears about the Foxes, and his daughter is with the Bears. PostgreSQL stops in this case with "more than one row returned by a subquery used as an expression". But it does so only on the day when the second Kim joins the club.

A join would find the right teams, but with two Kims in one team, all its players come out twice. `IN` asks only *whether* the team is on the list, so nothing is repeated.

If the inner query finds nothing at all, `IN` gives an empty result. With `=`, the comparison is with NULL, and the result is empty too.

## Afterwards

<details>
<summary>When may you write = in front of a subquery?</summary>

When it can never give more than one row, such as a mean or a search by a unique number. Otherwise it has to be `IN`.

</details>

<details>
<summary>What does SQLite do if the subquery behind = gives three rows?</summary>

It takes the first one and says nothing. PostgreSQL gives an error.

</details>
