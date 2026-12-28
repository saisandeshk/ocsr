---
name: problem-194-kv-cache-append
title: Room for twice as many
tags: [kv-cache, data-structures, inference]
difficulty: Intermediate
---

## Statement

A [cache for keys and values](inf-kv-autoregressive-cache) gets a new row for each word that a model writes. An array cannot grow, so the first idea is to make a new one that is a row longer, and to copy everything. For 4,000 words, that is 8 million copied rows. The second idea is to reserve room for the longest text there could be. That costs memory which most texts never use.

There is a way between the two, the one that Python's lists take. When the room is full, reserve *twice* as much and copy once. Then there is peace for a long time.

Write a class `GrowingCache`.

- `GrowingCache(d, room=4)` begins empty, with room for `room` rows of `d` numbers.
- `append(rows)` adds one or more rows, $(n, d)$, and returns all rows so far, $(\text{len}, d)$, as a view into its memory. If there is not enough room, double the room as often as it takes, in one step, and copy the old rows once.
- `len(cache)` is the number of rows in it.
- `cut(length)` takes back everything behind the first `length` rows. It is needed when [guessed words](research-spec-acceptance) turn out to be wrong. Nothing is copied, and the room stays.
- `room` is the number of rows for which there is room now, and `copied` how many rows have been copied into new memory in total. New rows that are written do not count as copied.

### Example

A prompt of 5 words, and then 4,000 words one by one. Fewer rows are copied than there are words.

```python
cache = GrowingCache(d=2)
print(cache.append(np.ones((5, 2))).shape, cache.room, cache.copied)
for word in range(4000):
    rows = cache.append(np.full((1, 2), float(word)))
print(rows.shape, cache.room, cache.copied)
cache.cut(3)
print(len(cache), cache.append(np.zeros((1, 2)))[-2:].tolist())
```

```text output
(5, 2) 8 0
(4005, 2) 4096 4088
3 [[1.0, 1.0], [0.0, 0.0]]
```

### Rules

- `append` with no rows, $(0, d)$, is allowed and changes nothing.
- `cut` with more rows than there are, or fewer than 0, is a `ValueError`, and the cache stays as it was.
- The rows are kept as `float64`. What the caller does with the array that was passed in does not change the cache.
- An array that an earlier `append` has returned may keep old values after the memory has moved.

### Hints

<details>
<summary>Hint 1: two lengths</summary>

The memory has `room` rows, of which the first `len(cache)` are in use. Keep both numbers apart. What does `append` return?

</details>

<details>
<summary>Hint 2: many rows at once</summary>

A prompt with 1,000 rows can come into a cache with room for 4. Find the new room with a loop that only doubles a number. Reserve the memory once, after it.

</details>

## Theory

### Why doubling is cheap

With the last doubling, the memory grew from $\frac{r}{2}$ to $r$ rows, and at most $\frac r2$ rows were copied. Before that, it was at most $\frac r4$, then $\frac r8$. All together:

$$\frac r2 + \frac r4 + \frac r8 + \dots < r$$

And the room $r$ is less than twice the number of rows. So for $n$ rows, fewer than $2n$ were copied, however the rows came in. Spread over all calls, that is at most two for each row: *amortized* constant time. One call in a while is slow, and all together are fast.

If the room grew by a fixed number instead, say 100 rows, the copies would add up to $\frac{n^2}{200}$. Only a fixed *factor* makes the sum stay small.

### What it costs in memory

At worst, nearly half of the room is empty. While the rows are being moved, the old and the new memory exist at the same time: three times what is needed. On a graphics card that is nearly full, this is the moment at which it fails. So there one prefers [pages of a fixed size](inf-kv-paged-attention), which never have to be moved.

## Explanation

Returning a view costs nothing, and it is correct because attention only reads it. It is a promise that has to be kept: whoever writes into the view changes the cache.

`cut` only sets a number back. The old rows are still in memory and are overwritten by the next ones.

Doubling is not the only factor. Python's lists grow by an eighth, which wastes less memory and copies more often. The proof above works for any factor above 1.

## Afterwards

<details>
<summary>Why does an array that doubles its room when it is full copy fewer than two rows for each one added?</summary>

The copies halve going back in time: r/2 + r/4 + r/8 and so on is less than r, and r is less than twice the number of rows.

</details>

<details>
<summary>Why must the room grow by a factor and not by a fixed number of rows?</summary>

With a fixed number, there are ever more copies, each of the whole array. The total grows with the square of the length.

</details>
