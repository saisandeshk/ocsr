---
name: research-rope-relative-dot
title: Turned by row and by column
tags: [vision, embeddings, attention]
difficulty: Intermediate
---

## Statement

In a text, a word has one place. A [patch of a picture](vision-vit-patchify) has two, a row and a column. If one numbers the patches as one reads and uses the [rotation for texts](seq-embeddings-rope), the patch right below becomes a neighbor at a distance of 24, and the last patch of a row is next to the first one of the following row. The numbers say something that is not true.

So one splits the vector. The first half of its numbers is turned by the row, the second half by the column. The attention score of two patches then depends only on how many rows and how many columns lie between them.

- `turn_2d(x, rows, columns)` turns vectors $(N, d)$, where $d$ is a multiple of 4. `rows` and `columns` are arrays $(N,)$ with the place of each patch, whole numbers from 0 on. Within each half, the pairs and their speeds are those of a text with $d/2$ numbers.
- `scores(q, k, rows, columns)` returns the dot products of all queries with all keys after turning, $(N, N)$. Entry $(i, j)$ belongs to query $i$ and key $j$.

`compute_rope_angles(seq_len, dim)` returns the angles for the places 0 to `seq_len` $- 1$, $(\text{seq\_len}, \text{dim}/2)$, and `apply_rope(x, angles)` turns the neighboring pairs of `x`, $(T, \text{dim})$, by the angles of its rows.

### Example

All patches of a grid of 3 by 4 have the same query and the same key. So the score shows only the place. Seen from the patch in the middle row, second column:

```python
rng = np.random.default_rng(1)
rows, columns = np.divmod(np.arange(12), 4)
q, k = np.tile(rng.normal(size=8), (12, 1)), np.tile(rng.normal(size=8), (12, 1))
s = scores(q, k, rows, columns)
print(s[5].reshape(3, 4).round(2))
print(s[6].reshape(3, 4).round(2))
```

```text output
[[-0.31 -0.8  -0.61  0.08]
 [ 0.02 -0.47 -0.28  0.42]
 [ 0.02 -0.47 -0.28  0.41]]
[[ 0.41 -0.31 -0.8  -0.61]
 [ 0.74  0.02 -0.47 -0.28]
 [ 0.74  0.02 -0.47 -0.28]]
```

The second table is for the patch one step further to the right. Its numbers are the same, moved by one column.

### Rules

- The patches can come in any order, and places can be left out or appear twice.
- `x`, `q` and `k` are not changed.
- No loop over the patches.

### Hints

<details>
<summary>Hint 1: an angle for each patch</summary>

`compute_rope_angles` gives one row for each place. With an array of places as an index, `angles[rows]` has one row for each patch, in the order of the patches.

</details>

<details>
<summary>Hint 2: how many places</summary>

`seq_len` has to be large enough for the largest row, or the largest column.

</details>

## Theory

### Why the score depends on the distance only

Turning a query by $\alpha$ and a key by $\beta$ is the same, for their dot product, as turning only the query by $\alpha - \beta$: only the angle *between* two vectors counts. For a pair of the first half, the two angles are $r_i \omega$ and $r_j \omega$, so what counts is $(r_i - r_j)\,\omega$. For the second half it is $(c_i - c_j)\,\omega$. The score is the sum of both halves.

So a model can learn "look at the patch right above me" once, and it holds everywhere in the picture. It also holds for pictures of another size than in training.

### What gets lost

Each direction has only half of the numbers. And a score is a sum of a part for the rows and a part for the columns. "In my row *or* in my column" comes out of that by itself. "In my row *and* in my column" has to come from the softmax, which turns a sum into a product.

## Explanation

The same idea goes on: for a video, one splits the vector into three parts, for time, row and column. In a text with pictures, all parts of a word get the same number, so that for texts everything stays as it was. Several models that read pictures and texts together do exactly this.

For pictures, a smaller base than 10,000 is common, for example 100. A grid has 14 or 64 rows, not 100,000, and with the large base most of the pairs would hardly turn.

The learned [table of places](vision-vit-cls-position-embedding) has to be stretched for a larger picture. Here nothing has to be stretched: a new row gets the next angle.

## Afterwards

<details>
<summary>How are rotary positions used for pictures?</summary>

One half of each vector is turned by the row of the patch, the other half by its column. The score then depends on the distance in both directions.

</details>

<details>
<summary>Why is it wrong to number the patches of a picture like the words of a text?</summary>

Patches below each other get a large distance, and the end of a row becomes a neighbor of the start of the next. The model would have to unlearn that.

</details>
