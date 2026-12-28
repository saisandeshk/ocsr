---
name: db-sql-perf-indexing-basics
title: Which column comes first in an index?
tags: [sql, indexes, performance]
difficulty: Intermediate
---

## Statement

Whoever opens a chat room sees its newest messages. The table holds the messages of all rooms, in the order in which they came in, and it has millions of rows. Without help, the database reads all of them to find three. An index on two columns can bring this down to three, if the columns stand in the right order.

Write a script of two statements.

1. Create one index on `messages`.
2. Select `sent`, `author` and `text` of the three newest messages in the room `garden`, the newest first.

You can ask the database how it is going to work: write `EXPLAIN QUERY PLAN` in front of the `SELECT` for a moment, and press Run. `SCAN` means that it goes through everything. `SEARCH … USING INDEX` means that it goes to the right place at once.

### Example

The result of the second statement:

```text output
+------------------+--------+---------------+
| sent             | author | text          |
+------------------+--------+---------------+
| 2026-03-02 18:20 | Ben    | Rain tomorrow |
| 2026-03-02 07:45 | Ana    | Thank you     |
| 2026-03-01 10:15 | Cleo   | I have two    |
+------------------+--------+---------------+
```

### Rules

- In the plan of your query stands `SEARCH`, not `SCAN`, and there is no line `USE TEMP B-TREE FOR ORDER BY`. That line means that the rows are sorted first.
- The same index also helps with another question: all messages in one room since a certain time. It uses both columns for that.
- There is only one index on `messages`.
- No two messages in a room have the same time.

### Hints

<details>
<summary>Hint 1: write the index down</summary>

An index on two columns is a sorted list of pairs, sorted by the first column, and within equal values by the second. Write the list on paper for both orders, and mark the messages of `garden`. In which list do they stand side by side?

</details>

<details>
<summary>Hint 2: where the sorting has gone</summary>

If the entries of a room already stand in the order of their times, nobody has to sort them. The newest are at the end of the room's part, and an index can be read backward.

</details>

## Theory

### Two sorted lists

With `(sent, room)`, the list begins with the oldest message of all rooms. The ones of `garden` are scattered over it:

| sent | room |
| --- | --- |
| **03-01 08:00** | **garden** |
| 03-01 09:30 | music |
| **03-01 10:15** | **garden** |
| 03-01 12:00 | travel |
| **03-02 07:45** | **garden** |
| … | … |

With `(room, sent)`, each room is one piece, and in it, the times are in order:

| room | sent |
| --- | --- |
| **garden** | **03-01 08:00** |
| **garden** | **03-01 10:15** |
| **garden** | **03-02 07:45** |
| **garden** | **03-02 18:20** |
| music | 03-01 09:30 |
| … | … |

To find the end of the piece takes a handful of steps in a list of any length, as in every [search in sorted data](data-storage-binary-search). From there, three steps backward are enough.

### The rule behind it

Columns that are compared with `=` come first, and after them the one that is sorted by or compared with `<` and `>`. After the first inequality, the order of the list is of no more help: the rooms of all messages *since Monday* are mixed again.

## Explanation

These are the plans of SQLite for three indexes:

| Index on | Plan |
| --- | --- |
| `(sent, room)` | `SCAN messages USING INDEX` |
| `(room)` | `SEARCH messages USING INDEX (room=?)`, then `USE TEMP B-TREE FOR ORDER BY` |
| `(room, sent)` | `SEARCH messages USING INDEX (room=?)` |

The first line is the one to watch. An index is used, and still the database goes through the list from the newest message backward, until it has met three of `garden`. For a quiet room, that is nearly the whole list. The second one finds the room at once, but it has to fetch all its messages to know which are the newest.

An index on `(room, sent)` also answers questions about the room alone, since the list is sorted by room. It does not help with the time alone. So an extra index on `(room)` would add next to nothing here.

Every index has its price: each new message has to be entered into it, at its place. A table that is written all day and hardly ever read may be better off with none.

PostgreSQL plans in the same way, but it decides by estimated cost. With nine rows it reads the whole table even if there is an index, because that is quicker. For a look at real plans, one needs a table of realistic size.

## Afterwards

<details>
<summary>In which order do the columns of an index go?</summary>

First the ones that are compared with `=`, then the one that is sorted by or limited to a range.

</details>

<details>
<summary>Is a query quick if its plan says USING INDEX?</summary>

Not if it says `SCAN … USING INDEX`. Then the index is read from one end. `SEARCH` means that the database goes directly to the place where the answer begins.

</details>

<details>
<summary>An index is on (room, sent). Which questions does it help with?</summary>

Questions about one room, and about one room with a range of times. Not questions about the time alone.

</details>
