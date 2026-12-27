---
name: data-storage-hash-tables
title: A dictionary made of small lists
tags: [data-structures, hashing]
difficulty: Intermediate
---

## Statement

`prices["tea"]` takes the same time in a dictionary with ten entries and in one with ten million. No search is that fast. The trick is not to search at all: compute from the key *where* its entry has to be, and look only there. Databases use this structure for joins, for grouping and for finding pages in memory.

Build it yourself. A `HashTable` has a list of `capacity` *buckets*, and each bucket is a list of pairs `(key, value)`. The entry of a key belongs into the bucket with the number

$$b = \text{hash}(\text{key}) \bmod \text{capacity}$$

- `HashTable(capacity=8)` begins with empty buckets.
- `put(key, value)` enters the pair. If the key is there already, its value is replaced.
- `get(key, default=None)` returns the value of the key, or `default` if it is not there.
- `len(table)` is the number of keys.

When too many keys share a bucket, it becomes slow. So the table *grows*: as soon as a new key makes it hold more keys than it has buckets, `capacity` is doubled, and every pair goes to the bucket where it belongs now.

### Example

The integers from 0 on are their own hash. With four buckets, 1, 5 and 9 all land in bucket 1. The fifth key makes the table grow, and 5 moves to bucket 5.

```python
table = HashTable(capacity=4)
for key in [1, 5, 9]:
    table.put(key, key * 10)
print(table.buckets)
table.put(2, 20)
table.put(3, 30)
print(table.buckets)
print(table.get(9), table.get(13), len(table))
```

```text output
[[], [(1, 10), (5, 50), (9, 90)], [], []]
[[], [(1, 10), (9, 90)], [(2, 20)], [(3, 30)], [], [(5, 50)], [], []]
90 None 5
```

### Rules

- `table.capacity` and `table.buckets` can be read from outside. `buckets` is a list with `capacity` lists of tuples.
- Two keys are the same if `==` says so. The order within a bucket does not matter.
- No `dict` and no `set`.
- `put` and `get` look at the pairs of a single bucket. Only growing touches all of them.
- Replacing a value never makes the table grow.

### Hints

<details>
<summary>Hint 1: one place for the formula</summary>

`put`, `get` and growing all need the bucket of a key. Write a small method that returns it. When `capacity` changes, its answer changes with it.

</details>

<details>
<summary>Hint 2: equal buckets are not equal keys</summary>

1 and 5 share a bucket with four of them, and they are different keys. After you have found the bucket, what is left to do?

</details>

<details>
<summary>Hint 3: growing</summary>

Collect all pairs, make twice as many empty buckets, and put each pair into its new one. Why can a pair not stay where it was?

</details>

## Theory

### How long is a bucket?

A good hash spreads the keys evenly. Then a bucket holds $n / \text{capacity}$ of the $n$ keys on average. This number is called the *load*. Here it never gets above 1, so a look into a bucket meets about one other key, no matter how large $n$ is.

It is an average. With a bad hash, all keys land in one bucket, and the table is a slow list. It still gives the right answers.

### Is growing not expensive?

It moves all pairs, but it becomes rarer and rarer. A table that has grown from 1 to $n$ buckets has moved about

$$1 + 2 + 4 + \dots + \frac{n}{2} = n - 1$$

pairs. Spread over the keys that were entered, that is about one move for each. If the table grew by a fixed number of buckets instead, say by 100 each time, the moves would add up to about $n^2 / 200$.

## Explanation

The hash finds the bucket, and `==` finds the key. Both are needed: `hash(-1)` and `hash(-2)` are the same number in Python, and the table has to keep them apart.

A pair cannot stay where it is when the table grows, because the remainder changes. 5 leaves the remainder 1 when divided by 4, and 5 when divided by 8. A table that grows without moving its pairs loses them: they are still stored, and nobody looks there again.

Python's own `dict` has no lists in its buckets. If a place is taken, it tries another place that it computes from the hash, which is called *open addressing* and keeps everything in one piece of memory. PostgreSQL uses chains of pairs, as here, in its hash joins.

What a hash table cannot do is answer "all keys between 10 and 20". Neighbors are scattered on purpose. For that, one keeps the keys [sorted](data-storage-binary-search).

## Afterwards

<details>
<summary>Why does a hash table compare the keys, after the hash has led to the bucket?</summary>

Different keys can land in the same bucket. The hash says where to look, and only `==` says whether it is the right one.

</details>

<details>
<summary>What has to happen to the entries when a hash table gets more buckets?</summary>

Each one has to be put into its bucket again. The number of the bucket is a remainder by the capacity, and the capacity has changed.

</details>

<details>
<summary>Why is the capacity doubled, and not raised by a fixed number?</summary>

With doubling, all moves together are fewer than the keys that were entered. With a fixed step, the moves grow with the square of the number of keys.

</details>
