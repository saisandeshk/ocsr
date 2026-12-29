---
name: dw-slowly-changing
title: She has moved, and her old orders stay where they were (slowly changing dimension)
tags: [databases, analytics, data-modeling]
difficulty: Intermediate
---

## Statement

A customer has bought in Lima for three years and then moves to Quito. In the table of customers, one word is changed. The next morning, the report on sales by city is a different one, also for the last three years: Lima has lost her orders, and Quito has gained them. Nobody has sold anything. A warehouse for reports therefore does not write over such a value. It closes the old row and opens a new one, and each order points to the row that was valid on its day.

A `Row` has a `key`, the number that only the warehouse knows, the `id` of the customer in the shop, the `city`, and the days `since` and `until`. It is valid from `since` on and until the day *before* `until`. If `until` is `None`, it is valid until further notice. Days are whole numbers.

Write three functions.

- `load(rows, source, day)` brings the rows up to date and returns a new list. `source` is a dictionary from the id to the city, as the shop has it on this day.
    - A customer whose city has changed gets the end `day` in the row that is open, and a new row from `day` on.
    - A customer who is not in the rows, or has no open row, gets a new row.
    - A customer who is no longer in the source gets the end `day` in the open row.
    - For all others, nothing changes.
- `key_at(rows, id, day)` returns the key of the row that was valid on this day, or `None`.
- `sales_by_city(rows, orders, then)` returns a dictionary from the city to the sum of the amounts. An order is `(id, day, amount)`. If `then` is `True`, the city on the day of the order counts, otherwise the city in the *last* row of the customer.

### Example

```python
rows = load([], {"ann": "Lima", "bob": "Lima"}, day=1)
rows = load(rows, {"ann": "Lima", "bob": "Lima"}, day=2)
rows = load(rows, {"ann": "Quito", "bob": "Lima", "cleo": "Quito"}, day=3)
rows = load(rows, {"ann": "Quito", "cleo": "Quito"}, day=4)
print(*rows, sep="\n")

orders = [("ann", 1, 50), ("ann", 2, 30), ("ann", 3, 20), ("bob", 2, 10)]
print(sales_by_city(rows, orders, then=True))
print(sales_by_city(rows, orders, then=False))
```

```text output
Row(key=1, id='ann', city='Lima', since=1, until=3)
Row(key=2, id='bob', city='Lima', since=1, until=4)
Row(key=3, id='ann', city='Quito', since=3, until=None)
Row(key=4, id='cleo', city='Quito', since=3, until=None)
{'Lima': 90, 'Quito': 20}
{'Quito': 100, 'Lima': 10}
```

Both reports are right. They answer different questions: where was it sold, and what have the people bought who live there today?

### Rules

- New rows are appended at the end, in the order of the source. Their keys go on from the largest key there is, and begin with 1. No key is ever used a second time.
- `load` is called with days that never go backward. If it is called again with the same source, nothing changes.
- Rows are never removed, and the list that was passed in stays as it is.
- An order can arrive long after its day. `key_at` therefore has to find rows that have been closed for a long time.
- Each order belongs to a customer who had a valid row on that day.

### Hints

<details>
<summary>Hint 1: the open row of each customer</summary>

A dictionary from the id to the open row answers all four cases. Who is in it and not in the source? Who is in the source and not in it? For whom do the cities differ?

</details>

<details>
<summary>Hint 2: closing a row</summary>

A `Row` cannot be changed. `row._replace(until=day)` gives a new one, which has to stand at the same place in the new list.

</details>

## Explanation

The number that only the warehouse knows is what makes this work. The id of the shop names the customer. The key names the customer *during a certain time*. In a large table of orders, only the key is stored, and the city on the day of the order is found by a plain join, without looking at days. The work of finding the right version is done once, when the order is loaded.

The end of the interval does not belong to it. So the end of the old row is the same number as the beginning of the new one. There is no gap between them and no day with two rows. With "until day 2, from day 3" one has to think at every comparison, and with times instead of days there is always a gap, however small.

The mistake that is made most often is in the loading of late orders. An order from day 2 that arrives on day 9 must not get the open row. It gets the row that was valid on day 2. A program that always takes the newest one passes every test in which orders arrive on time.

The books call this *type 2*. To write over the value is *type 1*, and it is right if the old value was a typing error. The two are often mixed, column by column. The amount of data is no problem, because people move seldom. For something that changes every day, such as the age or the number of orders, one should not do this. It becomes a measurement and belongs into a table of facts.

A database that keeps [old versions for its readers](pg-visible-version) does the same thing for a short time, and with a different aim.

## Afterwards

<details>
<summary>What do type 1 and type 2 mean for a dimension that changes slowly?</summary>

Type 1 writes over the old value, and history is seen as if it had always been so. Type 2 closes the old row and adds a new one with its own key, and old facts keep the old description.

</details>

<details>
<summary>Why does the warehouse need its own key next to the id of the shop?</summary>

One customer has several rows, one for each period. The id is the same in all of them. Only a key of its own says which of them is meant.

</details>

<details>
<summary>Which row does an order get that arrives a week late?</summary>

The one that was valid on the day of the order, not the one that is open now.

</details>
