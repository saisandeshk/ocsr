---
name: col-zone-maps
title: Sorted by two columns at once (zone maps and the Z-order)
tags: [databases, analytics, numpy]
difficulty: Intermediate
---

## Statement

A report asks for the sales of one week in one city, out of ten years and all cities. An index for every question would be larger than the data. Databases for reports do something cheaper. They cut each column into blocks and note only the smallest and the largest value of each block, a *zone map*. A block whose range does not meet the question is never read.

How much this saves depends on the order of the rows alone. If they are sorted by day, a question about days reads a few blocks, and one about cities reads all of them. Is there an order that is good for both? There is one that is decent for both, the *Z-order*. It takes the bits of the two numbers in turns and sorts by the number that this gives.

Write three functions. Columns are arrays of integers that are not negative.

- `zones(column, size)` returns two arrays, the smallest and the largest value of each block of `size` rows. The last block may be shorter.
- `z_order(x, y, bits)` returns one number for each row. Bit $i$ of `x` becomes bit $2i$, and bit $i$ of `y` becomes bit $2i + 1$, for all $i$ below `bits`.
- `to_read(maps, question)` returns the numbers of the blocks that have to be read, as an array. `maps` is a dictionary from the name of a column to its pair of arrays from `zones`. `question` is a dictionary from names to pairs `(low, high)`, and a row fits if all these columns are within their limits, both included.

### Example

A quarter of a million rows in 256 blocks, with random days and cities. Three questions: 16 of 1024 days, 16 of 1024 cities, and both.

```python
rng = np.random.default_rng(0)
day, city = rng.integers(0, 1024, (2, 2**18))
some = 500, 515
questions = {"day": some}, {"city": some}, {"day": some, "city": some}
orders = {
    "as they came": np.arange(2**18),
    "by day": np.argsort(day),
    "Z-order": np.argsort(z_order(day, city, 10)),
}
for name, order in orders.items():
    maps = {"day": zones(day[order], 1024), "city": zones(city[order], 1024)}
    print(f"{name:12}", [len(to_read(maps, q)) for q in questions])
```

```text output
as they came [256, 256, 256]
by day       [6, 256, 6]
Z-order      [45, 34, 5]
```

Sorted by day, the question about cities reads everything. In Z-order, each of the two questions reads less than a fifth of the blocks, and the one about both together reads 5 of 256.

### Rules

- `z_order` works on whole arrays, with a loop over bits and not over rows. The result has the type `np.int64`, and `bits` is at most 31.
- A block has to be read if its range meets the limits in *each* column of the question. An empty question reads all blocks.
- A block that is to be read may turn out to have no row that fits. A block that has one must never be left out.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the smallest of each block without a loop</summary>

`np.minimum.reduceat` takes an array and the places where the pieces begin.

</details>

<details>
<summary>Hint 2: when do two ranges meet?</summary>

It is shorter to say when they do not: one of them ends before the other begins. Turn that around, and combine the columns with `&`.

</details>

<details>
<summary>Hint 3: one bit at a time</summary>

`x >> i & 1` is bit $i$ of every row. Shift it to its new place and add it to the result. The types matter: if a column has a small type, the shift to the left leaves nothing.

</details>

## Theory

### How much one can hope for

Let the table have $n$ blocks. Sorted by one column, a narrow question on it reads about 1 block, and one on the other column all $n$.

In Z-order, a block contains rows whose numbers begin with the same bits. The first bits come from both columns in equal parts. So a block is a small square: it covers about $1 / \sqrt n$ of the days and $1 / \sqrt n$ of the cities. A narrow strip of days crosses $\sqrt n$ squares. With $n = 256$ that is 16, and 32 if the strip lies across a border, as in the example. The few more come from the blocks being cut after so many rows, and not exactly at the borders of the squares.

The same thing with $k$ columns gives $n^{1 - 1/k}$ blocks. For $k = 2$ this is a great gain, for $k = 6$ hardly any. So choose two or three columns, those that people really ask about.

## Explanation

A zone map says "certainly not here" or "maybe here", never "here". It is therefore allowed to be too wide, and never too narrow. It has the same nature as a [filter of bits](data-storage-bloom-filter), and is even cheaper. Two numbers for a block of a hundred thousand rows are nothing.

It works without any effort for columns that grow along with time. New rows go to the end, so the blocks are sorted by day on their own. It fails for a column in random order: every block then contains a small and a large value, and nothing can be skipped, as in the first line of the example. A single outlier is enough to spoil a block.

The bits must have equal weight. If one column goes up to 1000 and the other one to a billion, the first bits all come from the second one, and the order is that of the second column alone. Real systems therefore first replace each value by its rank, or by the number of its range.

PostgreSQL calls such an index BRIN. Parquet files have the smallest and the largest value for every group of rows. Snowflake, BigQuery and ClickHouse use the same idea, and Delta Lake has a command for the Z-order. A newer curve named after Hilbert avoids the jumps of the Z and is a little better.

## Afterwards

<details>
<summary>What is a zone map, and when is it of no use?</summary>

The smallest and largest value of each block of a column. If the values lie in random order, every block has a wide range, and none can be skipped.

</details>

<details>
<summary>What does the Z-order do, and what does it cost?</summary>

It takes the bits of several columns in turns, so that rows near each other are similar in all of these columns. Each single question reads more blocks than with a table that is sorted for it: with two columns, about the square root of all blocks.

</details>

<details>
<summary>Why not put ten columns into the Z-order?</summary>

Each of them gets only a tenth of the first bits. A block then covers a large part of the range of every column, and hardly any block can be skipped.

</details>
