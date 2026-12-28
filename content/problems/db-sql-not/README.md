---
name: db-sql-not
title: The list that comes back empty
tags: [sql, null]
difficulty: Intermediate
---

## Statement

In an office, whoever waters a plant writes it into a table. On Friday, you want to know which plants nobody has watered this week. The question is about rows that are *not there*, and for this kind of question SQL has a trap that everyone falls into once: one careless entry, and the list of thirsty plants is empty.

The table `waterings` holds this week's entries. Write a query that lists the plants without any entry, in one column `plant`.

### Example

```text output
+--------+
| plant  |
+--------+
| Cactus |
| Palm   |
+--------+
```

### Rules

- `plant_id` is NULL where somebody forgot to write down which plant it was. Such an entry does not count for any plant.
- The plants come in alphabetical order.

### Hints

<details>
<summary>Hint 1: look at the inner query alone</summary>

`SELECT plant_id FROM waterings` gives the list of plants that were watered. What stands in it besides numbers?

</details>

<details>
<summary>Hint 2: what NOT IN has to know</summary>

"2 is not in the list" means that 2 differs from every entry. Can the database say this about an entry that is unknown?

</details>

<details>
<summary>Hint 3: another question</summary>

Ask for each plant: *is there an entry for it?* `NOT EXISTS (SELECT 1 FROM waterings w WHERE …)` keeps the plants for which no entry is found.

</details>

## Theory

### One NULL spoils the whole list

`2 NOT IN (3, 1, NULL)` is short for

```sql
2 <> 3 AND 2 <> 1 AND 2 <> NULL
```

The first two are true. The last one is unknown, because a [comparison with NULL](db-sql-is-null) always is. True and unknown together are unknown, and `WHERE` keeps only what is true. For plant 3, one part is false, so the whole is false. Not a single plant can pass, whatever is in the table.

`IN` does not have this trouble. `3 IN (3, 1, NULL)` is a chain of `OR`, and there one true part is enough.

`EXISTS` asks something else: is there a row for which the condition is true? A row with NULL does not match, so it is not found, and `NOT EXISTS` does its work undisturbed.

## Explanation

The cruel part is the time at which it happens. The query with `NOT IN` is right for months, until somebody leaves a field empty. Then it returns nothing, and an empty list of thirsty plants looks like good news.

Three ways are safe:

- `NOT EXISTS`, as in the solution.
- `NOT IN (SELECT plant_id … WHERE plant_id IS NOT NULL)`.
- `LEFT JOIN waterings … WHERE w.id IS NULL`: join everything, and keep the plants that found no partner.

The first is the one to get used to. PostgreSQL also runs it faster on large tables: it plans `NOT EXISTS` as a join, and `NOT IN` often as a search through the list for each row.

## Afterwards

<details>
<summary>What does x NOT IN (1, 2, NULL) give for x = 3?</summary>

Unknown. 3 differs from 1 and from 2, but whether it differs from an unknown value cannot be said. In a `WHERE`, the row is left out.

</details>

<details>
<summary>How do you ask for rows without a partner in another table?</summary>

With `NOT EXISTS`. It stays right even if the other table has empty entries.

</details>
