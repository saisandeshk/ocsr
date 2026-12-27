---
name: db-sql-limit
title: A page that shows nothing twice
tags: [sql]
difficulty: Intermediate
---

## Statement

A company collects ideas, and everyone can vote. The website shows three ideas per page, the most popular first. Now people complain: an idea stands on page 1 and again on page 2, and another one is on no page at all. Both have the same number of votes.

Write the query for page 2, so the ideas 4 to 6 of the whole order: `id`, `title` and `votes`. Of two ideas with the same number of votes, the newer one comes first. That is the one with the larger `id`.

### Example

```text output
+----+-------------+-------+
| id | title       | votes |
+----+-------------+-------+
|  5 | New chairs  |     7 |
|  3 | More plants |     7 |
|  4 | Quiet room  |     6 |
+----+-------------+-------+
```

### Rules

- A page has three rows. If there are fewer than six ideas, page 2 has what is left, or nothing.
- The rows come in the order of the page.

### Hints

<details>
<summary>Hint 1: skip and take</summary>

`LIMIT` says how many rows you want, and `OFFSET` how many are skipped before that. How many ideas stand before page 2?

</details>

<details>
<summary>Hint 2: who is third?</summary>

Several ideas have 7 votes. If you sort by the votes only, which of them is the third? Nobody has told the database.

</details>

## Theory

### Page by page, each time a new query

Page 1 and page 2 are two queries, and nothing connects them. Each sorts all ideas and cuts out a piece. The pieces fit together only if both have sorted *in the same way*.

`ORDER BY votes DESC` does not promise that. Among ideas with 7 votes, any order is right, and the database takes the one that costs least. It can change with the plan, with a new index, with the number of processors. If two tied ideas change places at the border of a page, one of them is shown twice and the other never.

The remedy is an order without ties, a *total order*: add a column whose values never repeat. The `id` is always such a column.

## Explanation

With the `id` as a second key, every idea has one fixed place, and the pages are cuts through the same list.

Two troubles remain. If somebody votes while you read page 1, the list itself changes. And `OFFSET 30000` does not jump: the database finds 30,000 rows and throws them away, so late pages are slow. For both, one remembers the last row of the page instead of a number:

```sql
WHERE (votes, id) < (7, 12)
ORDER BY votes DESC, id DESC
LIMIT 3
```

This says "go on after the idea 12 with 7 votes". With an index on both columns, every page is equally fast.

`LIMIT` without any `ORDER BY` gives three rows of the choice of the database. That is good for a glance at a table, and for nothing else.

## Afterwards

<details>
<summary>Why can a row appear on two pages, although the query sorts the rows?</summary>

If several rows have the same key, their order is not fixed, and it can differ from one query to the next. A last key that never repeats, such as the `id`, settles it.

</details>

<details>
<summary>Why is OFFSET slow for late pages?</summary>

All rows before the page are found first, and then thrown away. It is better to go on after the last row that was shown.

</details>
