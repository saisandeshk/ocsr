---
name: db-sql-and-filter
title: French and Arabic, in two rows
tags: [sql, sets]
difficulty: Intermediate
---

## Statement

A clinic keeps a list of its interpreters. Whoever speaks three languages stands in it three times, once for each. Tonight, a patient speaks only Arabic, and the doctor speaks only French. Who can help?

Write a query that lists the people who speak both French and Arabic, in one column `person`.

### Example

```text output
+---------+
| person  |
+---------+
| Amina   |
| Youssef |
+---------+
```

### Rules

- Every person appears once, and the names come in alphabetical order.
- Different people have different names.
- Somebody may have been entered twice for the same language. This does not make a second language.

### Hints

<details>
<summary>Hint 1: one row at a time</summary>

`WHERE` looks at one row, decides, and goes on to the next. Is there a row whose language is French and also Arabic?

</details>

<details>
<summary>Hint 2: two lists</summary>

The people who speak French are one list, and those who speak Arabic are another. What do the two have in common? SQL has a word that stands between two queries and answers this.

</details>

## Theory

### A condition sees a single row

In everyday language, "speaks French and Arabic" is said about a person. In this table, a person is spread over several rows, and `AND` joins two conditions on the *same row*. No row can have two languages in one place, so

```sql
WHERE language = 'French' AND language = 'Arabic'
```

is never true. With `OR`, it finds everyone who speaks one of them, which is a different question.

Whenever a question is about something that is spread over several rows, a single `WHERE` cannot answer it. One needs sets of rows: put two lists together, or group the rows and look at the group.

## Explanation

`INTERSECT` returns what stands in both results, each entry once. Nothing else has to be done about people who were entered twice.

There is a second way, by counting:

```sql
SELECT person
FROM speaks
WHERE language IN ('French', 'Arabic')
GROUP BY person
HAVING COUNT(DISTINCT language) = 2
```

It scales better to "speaks all of these five". The `DISTINCT` is what keeps Bruno out, who has French twice. `COUNT(*) = 2` would send him to the patient.

The other relatives are `UNION`, for what stands in one of the lists, and `EXCEPT`, for what stands in the first and not in the second: French, but not Arabic.

## Afterwards

<details>
<summary>Why does WHERE language = 'French' AND language = 'Arabic' never find anybody?</summary>

The condition is checked on one row at a time, and a row holds one language. The two languages of a person stand in two rows.

</details>

<details>
<summary>Name two ways to find the people who have both of two entries.</summary>

`INTERSECT` between a query for each entry. Or group by person and ask with `HAVING` whether the number of different entries is 2.

</details>
