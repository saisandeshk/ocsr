---
name: db-sql-perf-execution-context
title: Which reference has no index? (a database that tells about itself)
tags: [sql, indexes, metadata]
difficulty: Advanced
---

## Statement

Deleting one customer takes a minute. The database must not leave an order behind that points to nobody, and so it looks for orders of this customer. There is no index on that column, so it reads all orders. This is one of the most frequent reasons for a slow database, and nobody notices it until the tables are large.

A database can be asked about itself. In SQLite, `sqlite_schema` lists all tables, and some functions return a table about one of them:

| function | one row for each | columns that you need |
| --- | --- | --- |
| `pragma_foreign_key_list('orders')` | reference to another table | `"from"`: the column that refers |
| `pragma_index_list('orders')` | index of the table | `name` |
| `pragma_index_info('orders_by_day')` | column of the index | `seqno`: its place, from 0 on, and `name` |

The argument can also be a column of a table that stands further left in the `FROM`.

Find all columns that refer to another table and have no index that helps. An index helps if the column stands in its *first* place.

### Example

The result for the tables below:

```text output
+--------+----------+
| tbl    | col      |
+--------+----------+
| lines  | product  |
| orders | customer |
+--------+----------+
```

### Rules

- The columns are called `tbl` and `col`, sorted by both.
- A primary key over several columns has an index of its own, and `pragma_index_list` shows it.
- Your query has to work for other tables as well. The tests add some.
- `from` is a word of SQL, so as the name of a column it stands in double quotes.

### Hints

<details>
<summary>Hint 1: all tables, and their references</summary>

`FROM sqlite_schema AS t JOIN pragma_foreign_key_list(t.name) AS f` gives one row for each reference of each table. `sqlite_schema` has a column `type`, which is `'table'` for tables.

</details>

<details>
<summary>Hint 2: there is none</summary>

You are looking for references for which something does *not* exist: an index of the same table whose first column is this one. For that there is `NOT EXISTS`, with a query inside that joins the other two functions.

</details>

## Theory

### Why only the first place counts

An index on `(day, customer)` is a list that is sorted by day. The orders of one customer are scattered over all of it, as the people with the first name Ana are in a telephone book. So for the question "which orders does customer 7 have?" it is of no use.

The other way round, an index on `(customer, day)` helps with both questions: "which orders of customer 7?" and "which of them since March?".

### Who needs these indexes?

The table that is referred to has its index anyway, since its column is a key. The side that *refers* gets none by itself, in SQLite as in PostgreSQL. It is needed whenever a row on the other side is deleted, and for each join from the customer to the orders, which is what most pages of a program ask for.

## Explanation

The query reads as the sentence that was asked: references, for which no index exists whose first column is the one that refers.

`lines` has the primary key `(purchase, product)`. Its index begins with `purchase`, so that reference is fine, and `product` is not. In `orders` there is an index with `customer` in it, but in the second place.

Every database has such tables about itself. In PostgreSQL and many others they are called `information_schema` and `pg_catalog`. With them one can check a rule for a whole database, and the check can run each night: no table without a primary key, no reference without an index, no column for money as a floating-point number.

## Afterwards

<details>
<summary>Why does a column that refers to another table need an index?</summary>

When a row of the other table is deleted, the database looks for rows that refer to it. Without an index it reads the whole table. Most joins need it, too.

</details>

<details>
<summary>An index has the columns (day, customer). Does it help to find all orders of one customer?</summary>

No. It is sorted by day, and the orders of a customer are scattered over it. The column has to stand in the first place.

</details>
