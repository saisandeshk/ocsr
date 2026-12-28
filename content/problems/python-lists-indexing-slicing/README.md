---
name: python-lists-indexing-slicing
title: The last k, and what happens at 0 (slices)
tags: [python, lists, slicing]
difficulty: Beginner
---

## Statement

The last tenth of the data is kept for the test: `k = len(data) // 10`, then `data[:-k]` to learn from and `data[-k:]` to test with. One day somebody tries it with 8 rows. Now `k` is 0, and `-0` is 0. The first slice is empty, the second holds all rows, and the program tests on everything after it has learned from nothing. No error appears, because a slice never fails. It takes what is there.

Write two functions that also work at the edges. `items` can be a list, a text or a tuple.

- `split_end(items, k)` returns a pair: everything but the last `k` items, and the last `k` items.
- `page(items, number, size)` returns page `number`, counted from 1, if `size` items stand on each page. The last page may be shorter. If there is no such page, it raises an `IndexError`.

### Example

```python
rows = ["a", "b", "c", "d"]
for k in (1, 0):
    print(k, (rows[:-k], rows[-k:]), split_end(rows, k))
print(split_end("python", 2), split_end(rows, 9))
print(page(rows, 2, 3), rows[-3:0])
```

```text output
1 (['a', 'b', 'c'], ['d']) (['a', 'b', 'c'], ['d'])
0 ([], ['a', 'b', 'c', 'd']) (['a', 'b', 'c', 'd'], [])
('pyth', 'on') ([], ['a', 'b', 'c', 'd'])
['d'] []
```

The last output is what one gets for page 0 with `items[(number - 1) * size : number * size]`: nothing, and no word about it.

### Rules

- If `k` is larger than the number of items, all of them are the last ones, and the first part is empty. If `k` is below 0, raise a `ValueError`.
- Page 1 always exists, also for no items at all. Then it is empty.
- Page 0 and pages below it do not exist. `size` is at least 1.
- The parts have the same type as `items`, and `items` is not changed.

### Hints

<details>
<summary>Hint 1: count from the front</summary>

The trouble comes from the minus. At which position does the second part begin, counted from the front? This number is right for `k = 0` as well. When does it become negative, and what does a slice make of that?

</details>

<details>
<summary>Hint 2: which pages are there?</summary>

A page above 1 exists if at least one item stands on it, that is, if its first position is a position of the list.

</details>

## Theory

### Two meanings of a negative number

In `items[a:b]`, a negative number is counted from the end: `-2` stands for `len(items) - 2`. That is short to write, and it has a gap. "Zero from the end" cannot be written, since `-0` is the same number as `0`, which means the beginning.

```text
 a  b  c  d
0  1  2  3  4        from the front
-4 -3 -2 -1          from the end: there is no number for the last border
```

What lies outside is pulled to the edge: `[1, 2, 3][1:100]` is `[2, 3]`. An index on its own is strict: `[1, 2, 3][100]` raises an `IndexError`.

## Explanation

If a computed number goes into a slice, ask what happens when it is 0 and when it is negative. With `len(items) - k`, 0 is fine, but a `k` that is too large makes the number negative, and it is suddenly counted from the end again. `max(…, 0)` closes this second gap.

`items[len(items):]` is empty and not an error, which is exactly what is needed here.

That slices never fail is often welcome. The last batch may be shorter, and no special case is needed. The price is that a wrong number is not noticed. Where a wrong number can come from outside, such as the number of a page in an address, check it yourself.

In NumPy and pandas, slices of arrays behave in the same way, and `df.tail(0)` is an empty table: there somebody has thought of it.

## Afterwards

<details>
<summary>What is <code>x[-k:]</code> for <code>k = 0</code>, and what is <code>x[:-k]</code>?</summary>

The first is all of `x`, the second is empty, exactly the opposite of what was meant. `-0` is 0, and 0 is the beginning.

</details>

<details>
<summary>What do <code>[1, 2, 3][5]</code> and <code>[1, 2, 3][5:]</code> do?</summary>

The first raises an `IndexError`, the second returns an empty list. An index must exist, a slice takes what is there.

</details>
