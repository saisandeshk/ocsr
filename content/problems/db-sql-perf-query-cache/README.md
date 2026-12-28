---
name: db-sql-perf-query-cache
title: The late message that must not win
tags: [sql, caching, upsert]
difficulty: Advanced
---

## Statement

A shop keeps its prices in a second table, a cache, so that the busy main database is asked less often. For each new price, the main database sends a message, and the cache follows. But messages travel on several ways. Some overtake others, and some arrive twice. If the cache believes the message that came *last*, an old price can replace a new one, and it stays there until the next change.

So each message has a `version`. It counts the changes of a product: 1, 2, 3 and so on. A message only counts if its version is higher than the one in the cache.

Write a script of two statements.

1. Bring the table `cache` up to date with the table `messages`.
2. Select `product_id`, `price` and `version` from `cache`, sorted by `product_id`.

### Example

The messages have arrived in the order of their `id`. For product 2, version 3 came after version 4.

```text output
+------------+-------+---------+
| product_id | price | version |
+------------+-------+---------+
|          1 |  1990 |       3 |
|          2 |   650 |       4 |
|          3 |  1150 |       2 |
|          4 |    75 |       8 |
+------------+-------+---------+
```

### Rules

- After the first statement, `cache` holds the highest version of each product that occurs in the cache or in the messages, with the price that belongs to it.
- A product that is not in the cache yet gets a row.
- Two messages with the same product and the same version are the same message, with the same price.
- `messages` can also be empty.

### Hints

<details>
<summary>Hint 1: one statement for both cases</summary>

`INSERT INTO cache SELECT … FROM messages … ON CONFLICT (product_id) DO UPDATE SET …` inserts a row or, if the product is there already, changes it. The row that did not fit in is called `excluded`.

</details>

<details>
<summary>Hint 2: only if it is newer</summary>

After the `SET` there may be a `WHERE`. In it, compare the version of the row in the cache with the one of `excluded`. If the condition is false, nothing happens.

</details>

<details>
<summary>Hint 3: an error near DO</summary>

After `FROM messages`, SQLite takes an `ON` for the beginning of a join condition. Write `WHERE true` before `ON CONFLICT`, and it knows that the `SELECT` is over.

</details>

## Theory

### Why the order does not matter any more

Let a cache apply the rule "keep the higher version". After any number of messages, it holds the maximum of all versions that it has seen. A maximum does not depend on the order, and it does not change if a number occurs twice:

$$\max(3, 4) = \max(4, 3) = \max(4, 3, 4)$$

So the messages may come in any order and any number of times. The result is the same as if each had come once and in order. With the rule "keep the last one", none of this is true.

## Explanation

Most systems that deliver messages promise *at least once*: a message whose confirmation gets lost is sent again. A receiver that can bear repetitions is called [idempotent](agentic-state-idempotent-execution). The version makes the cache idempotent *and* independent of the order, with one comparison.

The time of a message is a tempting substitute for the version. But the clocks of two computers never agree exactly, and two changes can fall into the same millisecond. A number that the main database counts up in the same transaction as the change has neither problem.

Often the cache is not even told the new price. The entry is deleted, and the next reader fetches it again. That has a gap too. A reader fetches the old price and is held up. Meanwhile, the price changes and the entry is deleted. Then the reader wakes up and writes the old price into the cache. A comparison of versions closes this gap as well.

In PostgreSQL, the statement looks almost the same, but one `INSERT … ON CONFLICT DO UPDATE` may not touch the same row twice. Two messages for one product in the same statement are an error there. One first picks the highest version of each product, for example with [`ROW_NUMBER`](db-sql-row-number).

## Afterwards

<details>
<summary>Why is the last message that arrives not always the right one?</summary>

Messages can overtake each other. The order of arrival is not the order of the changes.

</details>

<details>
<summary>How does a version number protect a cache?</summary>

A message is applied only if its version is higher than the stored one. Late and repeated messages then change nothing.

</details>

<details>
<summary>What does excluded mean in an upsert?</summary>

The row that was to be inserted and that met an existing one. Its values can be used in `SET` and `WHERE`.

</details>
