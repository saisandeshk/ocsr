---
name: db-sql-perf-join-order
title: Begin where there are few rows
tags: [sql, joins, indexes, performance]
difficulty: Intermediate
---

## Statement

Which orders came from Malta? The country stands with the customer, so two tables have to be joined, and there are two ways. The database can go through all orders and look up the customer of each. Or it begins with the few customers in Malta and fetches the orders of each. For a shop with 20 million orders, the second way may get by with ten thousand rows. But it is only open if the database can find customers by their country, and orders by their customer.

Write a script of three statements.

1. and 2. Create two indexes that open the second way.
3. Select `name` (of the customer), `order_id` and `cents` of all orders from customers in `Malta`, sorted by `order_id`.

With `EXPLAIN QUERY PLAN` in front of the `SELECT`, Run shows the way that is taken, one step per line, the first step at the top. Take it away again when you are done, so that the script gives the orders.

### Example

The result of the last statement:

```text output
+------+----------+-------+
| name | order_id | cents |
+------+----------+-------+
| Ben  |        2 |   800 |
| Eli  |        5 |  2300 |
| Ben  |        7 |  3100 |
+------+----------+-------+
```

### Rules

- The plan begins with a search for the country, and goes on with a search for the orders of a customer. `SCAN` does not occur in it, and neither does `AUTOMATIC`. That word means that the database builds an index for this one query and throws it away afterward.
- At the end of the plan, there may be a line about sorting.

### Hints

<details>
<summary>Hint 1: which columns are searched?</summary>

The first step asks: which customers have the country Malta? The second asks, for each of them: which orders have this `customer_id`? Each question needs an index on the column that it searches in.

</details>

<details>
<summary>Hint 2: what is there already</summary>

`customers.id` is a primary key and can be searched without an index of its own. That helps the *first* way, from an order to its customer. For the way back, there is nothing yet.

</details>

## Theory

### Counting rows

In the example, there are 10 orders, and 3 of them come from the 2 customers in Malta.

- From the orders: 10 orders are read, and 10 customers are looked up. That makes 20 rows.
- From the customers: 2 customers are read, and 3 orders. That makes 5 rows.

In a shop with 20 million orders and 500 customers in Malta with 20 orders each, it is 40 million rows against 10,500. Both ways give the same result, since a join does not care which table comes first.

### Many tables

With $n$ tables, there are $n!$ orders in which they can be joined one after the other: 24 for four tables, and 3,628,800 for ten. A database cannot try them all, so it builds the best way for all pairs, from that the best way for all groups of three, and so on. For each step, it has to estimate how many rows will be left. The aim is to keep the results in between small.

## Explanation

The order in which you *write* the tables does not matter. `FROM orders JOIN customers` and `FROM customers JOIN orders` get the same plan. What decides is the estimated number of rows, and which searches are possible at all.

With an index on `country` only, SQLite still goes through all orders. It could find the customers in Malta quickly, but then it would have to go through all orders for each of them. An index opens a way only together with the ones that come after it.

A foreign key such as `customer_id` is the most frequent case of a missing index. The *referenced* side is a primary key and has one. For the *referencing* side, PostgreSQL and SQLite create none, and they do not warn. This becomes noticeable not only in joins but also when a customer is deleted: the database then has to check whether orders are left, and reads the whole table for it. MySQL creates this index by itself.

A database takes the second way if there are few customers in Malta. If half of all customers lived there, reading everything once and joining with a [hash table](data-storage-joins) would be better.

## Afterwards

<details>
<summary>Does it matter in which order I write the tables of a join?</summary>

Not for the result of an inner join, and as a rule not for the speed. The database chooses the order itself.

</details>

<details>
<summary>Why does a good plan begin with the table that leaves few rows?</summary>

Every row of the first step causes a search in the next one. Few rows at the start mean few searches.

</details>

<details>
<summary>Does a foreign key have an index?</summary>

Not in PostgreSQL and SQLite. The column that it points to has one, but the column itself needs one that you create.

</details>
