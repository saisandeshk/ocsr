---
name: sketch-count-min
title: The most frequent words, in a table that never grows (count-min sketch)
tags: [streaming, hashing, probability]
difficulty: Intermediate
---

## Statement

Which hundred songs are played most at the moment? A counter for each song is a dictionary with a hundred million entries, on each of a thousand machines. Nearly all of these counters are small and interest nobody. A *count-min sketch* has a table of fixed size and gives an answer for each song that is never too small, and seldom much too large.

The table has `depth` rows and `width` columns. In each row, a hash function of its own assigns a column to each item. If an item comes, one counts up its field in each row. Different items share fields, so each field is at least as large as the count of the item, and mostly larger. The *smallest* of the `depth` fields is the best estimate.

`column(item, row, width)` is given.

Write a class and a function.

- `Sketch(width, depth)` has a numpy array `table` with this many columns and rows, at first 0.
    - `add(item, times=1)` counts an item, and `count(item)` returns the estimate.
    - `merge(other)` returns a new sketch that would have come out if all items of both had been added to one.
- `heaviest(stream, k, sketch)` adds all items of the stream to the sketch and returns the `k` items with the largest estimates, as pairs `(estimate, item)`, the largest first. During this, it stores at most `k` items besides the table. After each item, look at its estimate. If it is among the stored ones, its number is brought up to date. If not, and there is still a place, it is stored. If there is no place, it takes the place of the stored one with the smallest number, provided that its own estimate is larger.

### Example

200,000 items from a hundred thousand different ones. A few are frequent, and nearly all are rare.

```python
rng = np.random.default_rng(0)
stream = rng.zipf(1.3, 200_000) % 100_000
true = np.bincount(stream, minlength=100_000)
sketch = Sketch(width=1000, depth=5)
top = heaviest(stream.tolist(), 5, sketch)
for n, item in top:
    print(item, n, true[item])
rare = np.flatnonzero(true == 1)[:1000].tolist()
print(np.median([sketch.count(item) for item in rare]))
print((true > 0).sum(), sketch.table.size)
```

```text output
1 50987 50971
2 20590 20578
3 12344 12322
4 8463 8449
5 6299 6270
19.0
15620 5000
```

The table has 5,000 numbers for 15,620 different items. The most frequent ones are found, with nearly exact numbers. For an item that came once, the estimate is useless.

### Rules

- Items are texts or whole numbers. `times` is at least 1.
- Both sketches in `merge` have the same shape, and neither of them is changed.
- If several stored items share the smallest number, any of them may go. In the result, equal estimates may be in any order.
- `count` changes nothing, and returns 0 for an empty sketch.
- 100,000 items take about a second.

### Hints

<details>
<summary>Hint 1: a row at a time</summary>

The fields of an item are `table[row, column(item, row, width)]` for each row. If you compute the columns once, you can use them for counting and for the estimate.

</details>

<details>
<summary>Hint 2: the smallest one of the stored</summary>

A dictionary from the item to its number is enough. `min` over `k` entries is only needed if a new item comes and there is no place. For most items one can see without it that they are too rare.

</details>

## Theory

### How much too large is the estimate?

Let $N$ be the number of all items and $w$ the width. In one row, the field of an item contains its own count and that of all others that land in the same column. For each of them, this happens with the probability $\frac{1}{w}$. So the excess is $\frac{N}{w}$ on average, or less.

By Markov's inequality, a number that is never negative is larger than $e$ times its mean with a probability of at most $\frac{1}{e}$. The estimate is only wrong by so much if this happens in *all* $d$ rows, and the rows are independent of each other. So

$$
P\left(\text{excess} > \frac{e N}{w}\right) \le e^{-d}
$$

With a width of 2,719 and a depth of 7, the error is at most a thousandth of $N$ in 999 of 1,000 cases. This is a table with 19,000 numbers, however many different items there are.

The error is measured against $N$ and not against the count of the item. That is why it is small for a song with a share of one percent, and huge for one that was played three times.

## Explanation

The estimate is never too small, since each field contains all counts of the item. That makes it a relative of the [Bloom filter](data-storage-bloom-filter), which can say "yes" by mistake but never "no". In both cases, the minimum (or the "and") over several rows is what makes a mistake unlikely, because a bad neighbor in one row is hardly one in the next row too.

That two sketches can be added is worth as much as the small size. Each machine counts its own stream, and once a minute somebody adds up the tables. With a list of the hundred best of each machine, this would not work: an item that is number 101 everywhere can be the first in the sum.

For the most frequent items, you need the second part as well, since a table does not know any names. One could not ask it "who is at the top?", only "how often was this one there?".

There are improvements. If one counts up only those of the fields that have the smallest value, the others stay more accurate, but then one cannot subtract, and adding two tables is less exact. To count only the last hour, one keeps 60 tables, one per minute, and drops the oldest.

Whoever only wants to know *how many different* items there were needs a [different method](algorithms-count-distinct).

## Afterwards

<details>
<summary>Why does a count-min sketch never report too small a number?</summary>

Each field that belongs to an item contains all its counts, and possibly those of others. So even the smallest of the fields is at least as large as the true number.

</details>

<details>
<summary>For which items is the estimate useful?</summary>

For the frequent ones. The error is about a fixed share of the number of all items, and it covers the count of a rare item completely.

</details>

<details>
<summary>What do width and depth decide?</summary>

The width decides how large the error is, the depth how unlikely a larger one is.

</details>
