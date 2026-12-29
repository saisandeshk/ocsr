---
name: col-star-join
title: Ask the small tables first, and the large one last (star join)
tags: [databases, analytics, numpy]
difficulty: Intermediate
---

## Statement

In a warehouse for reports, one table is huge and all others are small. The huge one has a row for each sale: which product, which store, which day, and the amount. The first three are only numbers of rows in the small tables. A drawing of this looks like a star, with the sales in the middle. Nearly every report has the same form:

```sql
SELECT store.region, SUM(amount)
FROM sales JOIN product ... JOIN store ... JOIN day ...
WHERE product.kind = 'toys' AND store.country = 'Peru' AND day.month = 12
GROUP BY store.region
```

To put complete rows together first and then throw nearly all of them away is a waste. It is better the other way round. The conditions are about the small tables, so they are answered there. What is left of each small table is a yes or no for each of its rows. With this, one goes through the sales *column by column*, and from the second column on one reads only the places that are still in the game.

Write `star_sum(keys, passes, codes, amount)`.

- `keys` is a dictionary from the name of a small table to a `Column` with one number per sale: the row in that small table.
- `passes` is a dictionary from names to Boolean arrays, one entry for each row of the small table. `True` means that this row satisfies the conditions. It has the same names as `keys`.
- `codes` is a pair of a name and an array of integers: the number of the group for each row of this small table.
- `amount` is a `Column` with one number per sale.

It returns an array with the sum of the amounts for each group, from 0 to the largest number in the array of `codes`.

A `Column` is given. `column.read()` returns all values as an array, and `column.read(places)` only those at the places in an array of integers. It counts in `column.count` how many values were read.

### Example

A million sales. Of the products 2 percent satisfy the condition, of the stores 10 percent, and of the days a quarter.

```python
rng = np.random.default_rng(0)
n, sizes = 10**6, {"product": 1000, "store": 200, "day": 364}
keys = {name: Column(rng.integers(0, size, n)) for name, size in sizes.items()}
passes = {
    "day": np.arange(364) % 4 == 3,
    "store": np.arange(200) < 20,
    "product": np.arange(1000) % 50 == 0,
}
amount = Column(rng.integers(1, 100, n))
region = np.arange(200) % 3

print(star_sum(keys, passes, ("store", region), amount))
print({name: column.count for name, column in keys.items()}, amount.count)
```

```text output
[8219. 9782. 7859.]
{'product': 1000000, 'store': 20697, 'day': 2023} 530
```

Of the four million numbers in the four columns, about a million were read, and nearly all of them in one column.

### Rules

- Read the columns of keys in the order of the share of `True` in `passes`, the smallest share first. The first one is read as a whole, and each further one only at the places that are left.
- The amounts and the numbers for the groups are only read at the places that are left at the end. For the numbers of the groups you may read a column of keys a second time.
- The sums are floats. A group without sales has the sum 0.
- If a small table has no `True` at all, only one column is read, or none.

### Hints

<details>
<summary>Hint 1: the join is an index</summary>

`passes["store"]` has one entry for each store, and `keys["store"]` gives the row of the store. What does `passes["store"][some_keys]` say?

</details>

<details>
<summary>Hint 2: places instead of rows</summary>

Carry an array of places along. At first, `np.flatnonzero` makes it from the first yes and no. After that, each further column makes it shorter: `places[...]`.

</details>

<details>
<summary>Hint 3: sums by group</summary>

`np.bincount` counts how often each number occurs. It has an argument that lets each occurrence count with a weight, and one for the smallest length of the result.

</details>

## Theory

### Why the smallest share comes first

Let the shares be $s_1, s_2, s_3$, in the order in which the columns are read, and $N$ the number of sales. The number of keys that are read is

$$
N \, (1 + s_1 + s_1 s_2)
$$

The last share is not in it. If two neighbors with the shares $a$ and $b$ change places, only the term between them changes, from $P a$ to $P b$, where $P$ is the product of all shares before. So it is better to have the smaller one first. In the example this gives a million times $1 + 0.02 + 0.002$. The other way round, it would be $1 + 0.25 + 0.025$.

This counts on conditions that have nothing to do with each other. If toys are sold in December more than at other times, the numbers are a little different, and the order is still a good guess.

## Explanation

The usual way to join is [a table of hashes](data-storage-joins). It is not needed here, because the numbers in the sales are the places in the small tables. A warehouse gives out such numbers for exactly this reason, 0, 1, 2 and so on, and does not use the article number of the shop.

To put the rows together only at the end has a name, *late materialization*. It fits together with [storage by columns](data-storage-columnar-storage). There, a complete row does not exist anywhere, and to make one costs a read in each column.

There is a limit. To read single places here and there is slower for each value than to read a column from beginning to end. If half of all places are left, one may as well read everything. Real systems read blocks of some thousand values and skip a block only if none of its places is left. For the same reason they apply the conditions block by block and not to the whole column at once.

In a system with many machines, the array of yes and no is sent to all of them, or a [filter of bits](data-storage-bloom-filter) in its place if the small table is not so small.

## Afterwards

<details>
<summary>What is a star schema?</summary>

One large table of facts, with a row for each event and numbers to measure, and around it small tables that describe products, stores, days and so on. The facts refer to them by number.

</details>

<details>
<summary>Why are the conditions on the small tables worked out before the large table is touched?</summary>

They are cheap there. The result is a yes or no per row, and with it most of the facts are ruled out after reading a single column.

</details>

<details>
<summary>What does "late materialization" mean?</summary>

One works with the numbers of the places that are left, column by column, and puts together the values of a row only for those that satisfy all conditions.

</details>
