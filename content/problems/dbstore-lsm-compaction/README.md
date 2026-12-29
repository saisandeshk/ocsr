---
name: dbstore-lsm-compaction
title: Every entry is written again and again, and it is still fast (LSM tree)
tags: [databases, storage, indexes]
difficulty: Advanced
---

## Statement

To change one row, a B+ tree reads a page and writes it back, anywhere on the disk. The *LSM tree* never changes anything on the disk. It collects changes in memory. When it has enough, it writes them out in one go, sorted by key. Such a sorted file is called a *run*. Before there are too many runs, it merges them into larger ones, and drops what has become old. Cassandra, RocksDB and many others store their data like this. The price is that each entry is copied several times during its life. How many times is a choice, and you will measure it.

A run is a list of pairs `(key, value)`, sorted by key, with each key once. The value `None` says that the key was deleted. Write a function and a class.

`merge(new, old, last)` makes one run of two. If a key is in both, the entry of `new` counts. If `last` is true, there are no older entries anywhere, so the entries with `None` are left out.

`Tree(limit, grow)` is an empty tree. It has the changes in memory and a list `levels` with one run for each level. Level $i$, counted from 0, may hold at most $\text{limit} \cdot \text{grow}^{\,i+1}$ entries.

- `put(key, value)` and `delete(key)` note the change in memory. As soon as `limit` different keys are there, they are merged into level 0, and the memory is empty again. If level 0 then holds more than it may, it is merged into level 1 and is empty afterwards, and so on downward. A level that is missing is added.
- `get(key)` returns the newest value, or `None`.
- `written` is a counter: the number of all entries in all runs that `merge` has made so far.

### Example

20,000 changes of 5,000 keys. On average, how often is an entry written, and how many levels does a search have to look at?

```python
rng = np.random.default_rng(0)
changes = rng.integers(5_000, size=20_000).tolist()
for grow in (2, 4, 16):
    tree = Tree(limit=50, grow=grow)
    for i, key in enumerate(changes):
        tree.put(key, i)
    sizes = [len(level) for level in tree.levels]
    print(grow, f"{tree.written / len(changes):.1f}", sizes)
```

```text output
2 8.9 [50, 0, 0, 566, 0, 3101, 4709]
4 8.0 [100, 695, 910, 4867]
16 13.1 [50, 4908]
```

With small steps between the levels, there are up to seven places to look at. With large ones there are two, and each merge copies the large level for a few new entries. The least copying is in between.

### Rules

- For a merge into level $i$, `last` is true if no deeper level has entries. So a sign for "deleted" stays as long as something older may lie below it.
- `delete` notes the deletion without looking whether the key exists. It counts like any other change.
- `merge` goes through both runs once. It returns a new list and does not change its arguments.
- `get` looks into the memory first and then at the levels from the top, and stops at the first entry for the key. In each level it uses a binary search.
- After a merge, a level may be empty, because only deletions met. It stays in `levels` as an empty list.
- `limit` is at least 1 and `grow` at least 2. Keys can be compared with `<`.

### Hints

<details>
<summary>Hint 1: two fingers</summary>

Put one finger on the first entry of each run. The smaller key goes into the result, and its finger moves on. If both keys are equal, only the new entry is taken, and *both* fingers move. When one run is at its end, the rest of the other one follows.

</details>

<details>
<summary>Hint 2: down the levels</summary>

A loop with a number `i` and a run that has to go into level `i`. Merge, and store the result there. If it is too long, take it as the next run, empty the level, and go on with `i + 1`.

</details>

<details>
<summary>Hint 3: deleted, or not there</summary>

If `get` finds an entry with `None`, it must stop and return `None`. If it went on looking, it would find the old value below.

</details>

## Theory

### What a level costs

Write $g$ for `grow`. Level $i$ is filled by portions from above, each about a $g$-th of what fits. The first portion is merged with an empty level, the next with one portion, and so on. Until the level is full, that is

$$1 + 2 + \dots + g = \frac{g\,(g + 1)}{2}$$

portions written for $g$ portions of new entries. So on each level, an entry is copied about $(g + 1) / 2$ times. For $n$ entries there are about $\log(n / \text{limit}) / \log g$ levels. Together:

$$\text{copies per entry} \approx \frac{g + 1}{2} \cdot \frac{\log(n / \text{limit})}{\log g}$$

This is smallest between $g = 3$ and $g = 4$. From there on it grows, while the number of levels falls. Most stores take 10: they accept some more copying in return for fewer places to look at.

### Why it is still faster

A B+ tree writes a page of 8,192 bytes for a row of 100 bytes: 80 times as much as needed. An LSM tree that writes each row 20 times writes a quarter of that, and it writes long files from the beginning to the end, where disks are fast. For reading it is the other way around. The B+ tree has one place for a key, and the LSM tree one place in each level.

## Explanation

The two counters in the example are two of three that such a store is judged by: how often each entry is written, at how many places one has to look, and how much room old entries take. A design can make two of them small, and pays with the third.

The mistake with the largest consequences is to drop the signs for "deleted" too early. The merge into level 0 removes the entry together with the sign, all looks fine, and the old value in level 2 is suddenly the newest one. In a system with several machines the same happens if a sign is removed before every machine has seen it.

A key that does not exist makes `get` look at every level. So real stores keep a [Bloom filter](data-storage-bloom-filter) for each file, which answers "certainly not here" from memory for nearly all of them.

Two things are simpler here than in RocksDB. There, a level consists of many files with separate ranges of keys, and only those that overlap are merged, so the work comes in small portions. And before a change goes into memory it is written to a log, or a power failure would lose it. That log is [the store that only adds](dbstore-log-file).

## Afterwards

<details>
<summary>What does an LSM tree do with a change, from the first moment to the last?</summary>

It notes it in a log and in memory. When the memory is full, it writes everything out as a sorted file. Later that file is merged with others, and the newest entry for each key survives.

</details>

<details>
<summary>What is write amplification, and how does the size ratio between the levels change it?</summary>

How many entries (or bytes) are written to the disk for each one that the user writes. A large ratio means that each merge copies a large level for few new entries: more writing, and fewer levels to search.

</details>

<details>
<summary>When may a sign for "deleted" be removed?</summary>

Only in a merge below which there is nothing older. Otherwise the old value would come back.

</details>
