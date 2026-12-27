---
name: data-storage-binary-search
title: Everything between two times
tags: [data-structures, searching]
difficulty: Beginner
---

## Statement

A server writes a line into its log for every request, with the time at the front. After a year there are a billion lines, sorted by time. Which of them belong to the ten minutes in which the site was down? Nobody wants to read a billion lines for that. In sorted data, it is enough to find two places: where the ten minutes begin, and where they end.

Write two functions.

- `first_at_least(times, x)` returns the position of the first entry that is `x` or larger. If all entries are smaller, it returns `len(times)`.
- `between(times, low, high)` returns the pair `(start, stop)`, so that `times[start:stop]` holds exactly the entries with `low <= t < high`.

`times` is a sorted list with $n$ entries, the smallest first. Entries may repeat.

### Example

The 5 stands there three times, and the first of them is the one to find. For 6, which is not in the list, the answer is the place where it would stand.

```python
times = [3, 5, 5, 5, 8, 12]
print(first_at_least(times, 5), first_at_least(times, 6), first_at_least(times, 99))
start, stop = between(times, 5, 12)
print(start, stop, times[start:stop])
```

```text output
1 4 6
1 5 [5, 5, 5, 8]
```

### Rules

- Write the search yourself, without `bisect`.
- One search in a list of a million entries looks at no more than 20 of them. `between` may search twice.
- The entries can be anything that `<` compares: integers, floats, texts.
- If nothing lies between `low` and `high`, `times[start:stop]` is empty. This is also the case for `low >= high`.
- `times` is not changed.

### Hints

<details>
<summary>Hint 1: ask for a border, not for a hit</summary>

Go through the list and ask of each entry "is it smaller than x?". Because the list is sorted, the answers are yes, yes, …, yes, no, …, no. You are looking for the place where they change. It exists even if `x` does not stand in the list.

</details>

<details>
<summary>Hint 2: two markers</summary>

Keep two positions, `low` and `high`, with this promise: everything before `low` is too small, and everything from `high` on is not. In the beginning, nothing is known, so they are 0 and $n$. Look at the entry in the middle. Which marker may move, and how far?

</details>

<details>
<summary>Hint 3: the second function</summary>

`between` needs no search of its own. What is the first entry that is too late?

</details>

## Theory

### Why 20 looks are enough

Before the search, the border can be in any of $n + 1$ places: before the first entry, between two entries, or behind the last. Each look at an entry in the middle rules out half of the places. After $k$ looks, a list with up to $2^k - 1$ entries is settled:

$$k = \lceil \log_2 (n + 1) \rceil$$

For a million entries, that is 20. For a billion, it is 30.

### The promise that makes it right

Searches of this kind are known for being wrong by one. What helps is a sentence that stays true from the first step to the last: *everything before `low` is smaller than `x`, and everything from `high` on is not.*

- If the middle entry is smaller than `x`, so is everything before it. `low` may jump behind it, to `mid + 1`.
- If it is not, nothing behind it is smaller either. `high` may come down to `mid`, but not below, since `mid` itself may be the answer.

Every step brings the markers closer together, so the loop ends. When they meet, the sentence says that this place is the border.

## Explanation

The loop never stops early, not even when it sees an entry that is equal to `x`. That entry might be the third of three equal ones. A search that returns the first hit it stumbles on gives *some* position, and the ten minutes would begin somewhere in the middle.

With the end left out, as in `low <= t < high`, one function does for both borders. The ranges also fit together without gaps and overlaps: ten to eleven, eleven to twelve. If the end should count as well, one needs the first entry that is *larger* than `high`. It is the same loop with `<=` in place of `<`.

Python has both as `bisect_left` and `bisect_right`, and NumPy as `np.searchsorted`. A database does the same on every page of an index, and that is why an index can answer "between" and a hash table cannot.

## Afterwards

<details>
<summary>How many entries does a binary search look at in a sorted list of a million?</summary>

About 20. Each look halves what is left, and $2^{20}$ is a little more than a million.

</details>

<details>
<summary>Why does the search not stop when it finds the value?</summary>

The value may stand there several times, and the first of them is wanted. The search looks for the border between "smaller" and "not smaller".

</details>

<details>
<summary>How do you get all entries of a range out of a sorted list?</summary>

Search for the first entry that belongs to it and for the first one that comes after it. Everything in between is the answer.

</details>
