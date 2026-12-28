---
name: numpy-fancy-indexing
title: The best three of each row
tags: [numpy, indexing, sorting]
difficulty: Intermediate
---

## Statement

A model gives each of a batch of texts a score for every one of 50,000 tokens. You want the best three of each row: which tokens they are, and their scores. Sorting everything would be a waste, and a loop over the rows is slow.

Write `top_k(scores, k)`. `scores` has the shape $(B, V)$. Return a pair `(indexes, values)`, both $(B, k)$. In each row, the best comes first. Of equal scores, the one with the lower index comes first.

NumPy has two functions that help. `np.argsort(x, axis=1)` returns for each row the indexes in sorted order. `np.take_along_axis(x, indexes, axis=1)` picks from each row the elements with these indexes.

### Example

```python
scores = np.array([[0.1, 2.0, 0.3, 2.0], [5.0, 1.0, 4.0, 3.0]])
indexes, values = top_k(scores, 3)
print(indexes)
print(values)
```

```text output
[[1 3 2]
 [0 2 3]]
[[2.  2.  0.3]
 [5.  4.  3. ]]
```

### Rules

- `k` lies between 1 and $V$.
- No loop over the rows.
- `scores` is not changed.

### Hints

<details>
<summary>Hint 1: from the largest down</summary>

`argsort` sorts upwards. If you turn its result around, equal scores come in the wrong order. What can you sort in place of the scores, so that the order is right by itself? And which `kind` of sorting keeps equal ones in their order?

</details>

<details>
<summary>Hint 2: picking from each row</summary>

`scores[indexes]` takes whole rows. You want element `indexes[b, j]` from row `b`. Either `take_along_axis` does it, or a second index with the number of the row that is stretched to the same shape.

</details>

## Theory

### One index array or two

`x[rows]` with one array picks rows. `x[rows, columns]` with two arrays of the same shape picks *pairs*: the elements $(r_0, c_0), (r_1, c_1), \dots$ If their shapes differ, they are stretched as in any arithmetic. So `x[np.arange(B)[:, None], indexes]` has the shape $(B, k)$, and `take_along_axis` writes this for you.

### You need not sort everything

Sorting $V$ numbers takes on the order of $V \log V$ steps. `np.argpartition(x, k)` puts the $k$ smallest at the front, in any order, and takes only on the order of $V$. Then one sorts these $k$. For a vocabulary of 50,000 and $k = 3$ this is several times faster. The price is that equal scores at the border are chosen in an unpredictable way.

`torch.topk` returns the same pair, values first. It also makes no promise about equal scores.

## Explanation

Sorting `-scores` with `kind="stable"` gives both wishes at once: falling scores, and rising indexes among equal ones. The other way, `argsort(scores)[:, ::-1]`, turns equal ones around as well.

For whole numbers without a sign, such as `uint8`, `-scores` runs over: the negative of 1 is 255. If such data may come, convert them first. For scores of a model this does not happen.

`indexes[:, :k]` is a view on the full table of indexes and holds it in memory. For a large vocabulary, a `.copy()` would let it go.

## Afterwards

<details>
<summary>What does `x[rows, columns]` give for two index arrays of the same shape?</summary>

One element for each pair, `x[rows[i], columns[i]]`, in the shape of the index arrays. Not a table of all combinations.

</details>

<details>
<summary>How do you find the three largest of a million numbers without sorting all of them?</summary>

`np.argpartition(-x, 3)[:3]` finds them in no particular order, in one pass. Sorting these three does the rest.

</details>
