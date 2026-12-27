---
name: db-sql-perf-materialized-view
title: A total that counts along
tags: [sql, triggers, performance]
difficulty: Advanced
---

## Statement

A screen in the office shows what each shop has sold so far. Every few seconds it asks the database, and every time the database adds up all sales since the beginning. The answer changes a little with each sale. The work does not have to be done from the start each time: keep the totals in a table, and let each new sale add itself to them.

Write a script of several statements.

1. Create the table `totals` with the columns `shop`, `sales` (how many) and `cents` (their sum), one row for each shop, filled from the sales that are there already.
2. Create a trigger on `sales`, so that every new row changes `totals`. A shop that sells for the first time gets a row.
3. At the end, select `shop`, `sales` and `cents` from `totals`, in the alphabetical order of the shops.

### Example

The result of the last statement:

```text output
+--------+-------+-------+
| shop   | sales | cents |
+--------+-------+-------+
| Center |     2 |  1750 |
| Harbor |     3 |  2000 |
+--------+-------+-------+
```

### Rules

- `totals` is a table, not a view.
- After every `INSERT` into `sales`, `totals` is right again, also if one statement brings several rows.
- Once a year, old rows are deleted from `sales`. `totals` keeps what it has counted, before and after that. So the trigger must not add up `sales` again.
- Sales are never changed in any other way.

### Hints

<details>
<summary>Hint 1: a trigger</summary>

`CREATE TRIGGER name AFTER INSERT ON sales BEGIN …; END;` runs the statements between `BEGIN` and `END` for each new row. In them, the new row is called `NEW`: its shop is `NEW.shop`.

</details>

<details>
<summary>Hint 2: enter it or add to it</summary>

For a new shop, a row has to be inserted, and for a known one, it has to be updated. SQL has a single statement for this: `INSERT INTO … VALUES … ON CONFLICT (shop) DO UPDATE SET …`. It needs to know that there can be only one row per shop, so `shop` has to be the primary key.

</details>

## Theory

### Work when writing or work when reading

The total is needed often, and computed from many rows. There are three places for the work.

| | reading | writing | always right? |
| --- | --- | --- | --- |
| add up each time | all sales | nothing | yes |
| store the result, renew it every night | one row per shop | nothing | until the next sale |
| count along | one row per shop | one more row for each sale | yes |

With 10 million sales and 50 shops, the first one reads 10 million rows to show 50 numbers. The third reads 50.

It works because a sum can be *continued*: the new total follows from the old one and the new row. The same is true for a number and for a [mean that is kept as number and sum](data-storage-group-by). It is not true for a median.

## Explanation

The primary key on `shop` does two things. It lets `ON CONFLICT` find the row, and it makes sure that no shop ever has two.

`excluded` is the row that could not be inserted. So `cents + excluded.cents` is the old total plus the new sale.

The price is paid when writing. Each sale now changes two tables, and all sales of a shop change the same row. If two tills sell at the same moment, one has to wait for the other. For very busy shops, one collects the sales of a minute and adds them in one go.

PostgreSQL has `CREATE MATERIALIZED VIEW` for the second line of the table. It stores the result of any query, and `REFRESH MATERIALIZED VIEW` computes it anew. It does not count along. SQLite has no such view, and a table with a trigger is the way.

A trigger is invisible to whoever inserts a sale. That is its strength, since nobody can forget it, and its weakness, since nobody expects it. If sales could be changed or deleted, each case would need a trigger of its own.

## Afterwards

<details>
<summary>What is the difference between a view and a materialized view?</summary>

A view stores the query and computes it at each reading, so it is always current. A materialized view stores the result. Reading is fast, and the result is old until it is renewed.

</details>

<details>
<summary>Which totals can be kept up to date without looking at the old rows?</summary>

Those that can be continued from the old result and the new row: numbers and sums, and what is computed from them. A median cannot.

</details>
