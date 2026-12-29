---
name: ads-persistent-tree
title: The median of any part of the list, from a tree that forgets nothing (persistent segment tree)
tags: [trees, persistence, order statistics]
difficulty: Mastery
---

## Statement

You have the response times of a day, and somebody asks for the median between 14:03 and 14:07, then for the 99th percentile of another hour, and so on, thousands of times. Sorting each part anew is slow. There is a tree that keeps a version of itself for every moment of the day, without storing it a thousand times. Two versions, subtracted from each other, are the time between them.

A node counts how many values lie in an interval `[lo, hi)` of whole numbers. It is a `Node(count, left, right)`: `left` is for the interval from `lo` to `mid`, and `right` for the one from `mid` to `hi`, where `mid = (lo + hi) // 2`. An interval of length 1 has no children. `None` stands for a tree without values. A node is never changed after it was made.

Write three things.

- `insert(node, lo, hi, value)` returns the root of a *new* tree that has one more `value`. The old tree stays valid. Everything that did not change is shared by both.
- `kth(old, new, lo, hi, k)`: the tree `new` was made from `old` by further inserts. It returns the `k`-th smallest of the values that were added in between, where `k = 0` is the smallest.
- `Ranges(values)` prepares a list of any numbers. `Ranges.kth(i, j, k)` returns the `k`-th smallest of `values[i:j]`, and `Ranges.below(i, j, x)` how many of them are smaller than `x`.

### Example

Five values go in, one after the other. The version after two of them still knows only these two. Then 20,000 random times and the medians of three parts.

```python
versions = [None]
for value in (5, 1, 6, 1, 3):
    versions.append(insert(versions[-1], 0, 8, value))
print([versions[2].count, versions[5].count])
print([kth(versions[2], versions[5], 0, 8, k) for k in range(3)])

rng = random.Random(0)
times = [round(rng.expovariate(1 / 50), 1) for _ in range(20_000)]
ranges = Ranges(times)
for i, j in ((0, 20_000), (5000, 5101), (19_990, 20_000)):
    print(ranges.kth(i, j, (j - i) // 2), ranges.below(i, j, 100))
```

```text output
[2, 5]
[1, 3, 6]
35.1 17316
36.8 85
25.2 9
```

### Rules

- `insert` makes one new node for each level and no more, and shares all others with the old tree: for the interval `[0, 1024)` that is 11 nodes. The value lies in `[lo, hi)`, and values can occur several times.
- `old` can be `None`. In `kth`, `k` is at least 0 and smaller than the number of values that were added.
- In `Ranges`, the values can be any numbers, also negative or fractions, and they can be equal. `i < j`, and `0 <= k < j - i`. What `kth` returns is one of the values. `x` does not have to occur among them.
- `below` also works for `i == j`, where the answer is 0.
- `values` is not changed. Each question takes a number of steps that grows with the logarithm of the length.

### Hints

<details>
<summary>Hint 1: which nodes does an insert touch?</summary>

The count changes in all intervals that contain the value, and these form one path from the root to a leaf. So make new nodes for this path. What do you do with the child that is not on it?

</details>

<details>
<summary>Hint 2: subtract two trees</summary>

Both trees have the same shape. The number of added values in an interval is the difference of two counts. If you know how many were added in the left half, on which side is the `k`-th one?

</details>

<details>
<summary>Hint 3: from any numbers to small whole ones</summary>

The tree wants whole numbers from 0 on. Sort the different values once and use their places. `bisect` finds the place of `x` for `below`, also if `x` is not in the list.

</details>

## Theory

### A version is a prefix

Let $T_i$ be the tree with the first $i$ values. In each node of $T_j$ the count is the number of values among the first $j$ that fall into its interval. The same node of $T_i$ has the number among the first $i$. The difference is the number among the values $i$ to $j - 1$, for every interval at the same time. So the tree for any part of the list never has to be built. It is there as a difference, and one walks down in two trees side by side.

It is the idea of prefix sums, with a tree in place of a number.

### What it costs

An insert makes $\lceil \log_2 m \rceil + 1$ nodes, if there are $m$ different values. For 20,000 values these are at most 16 for each, 320,000 in total. Storing each version as a whole would take 20,000 times up to 40,000 nodes.

## Explanation

The old version survives because nobody ever changes a node. This is the opposite of the usual tree, in which an insert goes down and counts up on the way. The change is small in the code: instead of `node.count += 1` you return a new node. Everything else follows. Two versions can be read by two threads without a lock, a version can be kept for as long as somebody needs it, and going back costs nothing.

`kth` has to use the counts of the left halves of both trees. A common mistake is to take the $k$-th of the new tree and to correct it afterwards by the old one. That does not work, since the two walks would go to different places.

Persistent structures are at work in many places: in the collections of functional languages, in version control, where a commit shares all unchanged folders with the one before, and in databases that let a long query see an old state while others write.

There are other ways to answer the same questions. A *wavelet tree* stores one bit for each value on each level and needs much less memory. If all questions are known in advance, one can also sort them and use an ordinary tree.

## Afterwards

<details>
<summary>What does it mean that a data structure is persistent?</summary>

A change gives a new version, and all old versions can still be used. They share everything that has not changed.

</details>

<details>
<summary>How many new nodes does an insert into a persistent balanced tree need?</summary>

One for each node on the path from the root to the changed place, so about the logarithm of the size. All other nodes are shared.

</details>

<details>
<summary>How do two versions of a counting tree answer a question about a part of a list?</summary>

Each version holds the counts for a prefix of the list. The difference of two counts in the same node belongs to the part between the two prefixes.

</details>
