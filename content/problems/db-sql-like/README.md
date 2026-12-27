---
name: db-sql-like
title: An underscore stands for any letter
tags: [sql, text]
difficulty: Intermediate
---

## Statement

A database has filled up with leftovers. By agreement, every table that may be thrown away has a name that begins with `tmp_`. You want the list of these tables, look over it once, and delete them. So this is a query in which a wrong row costs something.

The table `catalog` lists all tables with their size. Write a query that finds the ones that may go: `name` and `megabytes`.

### Example

```text output
+-------------+-----------+
| name        | megabytes |
+-------------+-----------+
| tmp_2025_03 |       900 |
| tmp_import  |       120 |
| TMP_users   |        45 |
+-------------+-----------+
```

### Rules

- The name begins with the four characters `tmp_`. Whether the letters are large or small does not matter.
- The largest come first. No two tables have the same size.

### Hints

<details>
<summary>Hint 1: a table too many</summary>

Try `name LIKE 'tmp_%'`. The templates for the invoices, `tmpl_invoice`, are in the list. At which place of the pattern does the `l` fit?

</details>

<details>
<summary>Hint 2: two characters with a meaning</summary>

In a pattern, `%` stands for any number of characters, and `_` for exactly one, whichever it is. If you mean the character itself, you have to say so. `LIKE … ESCAPE '\'` names a character that takes away the meaning of the next one.

</details>

## Theory

### The two wildcards

| Pattern | Finds | Does not find |
| --- | --- | --- |
| `'tmp%'` | `tmp`, `tmpl_invoice`, `tmp_users` | `old_tmp` |
| `'tmp_%'` | `tmpl_invoice`, `tmp_users`, `tmp1` | `tmp` |
| `'tmp\_%' ESCAPE '\'` | `tmp_users` | `tmpl_invoice`, `tmp1` |

`%` is rare in names, so everyone knows it. The underscore stands in every second name of a table or a file, and there it looks like itself. The pattern is right for all names that one has in mind, and for some more.

## Explanation

The backslash is a choice. `ESCAPE '!'` with `'tmp!_%'` does the same. PostgreSQL takes the backslash even without being told. SQLite has no such character unless you name one.

A second difference is quieter. In SQLite, `LIKE` does not distinguish `A` and `a`, for the 26 letters of English. PostgreSQL does, and has `ILIKE` for the other case. If you want the same in both, compare `LOWER(name)`.

One can also do without a pattern: `LOWER(substr(name, 1, 4)) = 'tmp_'`. Nothing in it has a second meaning. When the text that you search for comes from a user, this or an escape is necessary: whoever types `100%` into a search field does not mean "everything that begins with 100".

## Afterwards

<details>
<summary>What do % and _ stand for in LIKE?</summary>

`%` stands for any number of characters, also none. `_` stands for exactly one character, whichever it is.

</details>

<details>
<summary>How do you search for an underscore itself?</summary>

Put a character before it that takes its meaning away, and name this character: `LIKE 'tmp\_%' ESCAPE '\'`.

</details>
