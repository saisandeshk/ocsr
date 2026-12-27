---
name: research-flash-causal-block-skip
title: Tiles that a causal mask leaves out
tags: [attention, gpu, papers]
difficulty: Intermediate
---

## Statement

In a language model, a token may look at itself and at what came before it, but not ahead. So nearly half of all scores are hidden by the [causal mask](seq-attention-causal-mask). Computing them first and hiding them afterwards is wasted work.

A fast kernel such as FlashAttention computes the scores in *tiles*: `block_q` queries (rows) by `block_k` keys (columns). A tile can lie completely behind the mask, and then it need not be computed at all. The query at position $i$ may look at the key at position $j$ if $j \le i$. For $n$ tokens, there are three kinds of tiles:

| | |
| --- | --- |
| `#` | every query of the tile may look at every key: no mask is needed |
| `+` | some pairs are allowed and some are not: compute the tile, and hide a part of it |
| `.` | no query may look at any key: leave the tile out |

Write two functions.

- `tile_map(n, block_q, block_k)` returns a list of strings, one for each row of tiles, with one of these signs for each tile.
- `wasted_scores(n, block_q, block_k)` returns how many scores are computed and then hidden.

### Example

Ten tokens. The last row has only one query left, and it may look at everything.

```python
for row in tile_map(10, 3, 2):
    print(row)
print(wasted_scores(10, 3, 2), wasted_scores(10, 10, 10))
```

```text output
++...
##+..
###++
#####
15 45
```

### Rules

- Tiles are cut from the beginning. If $n$ does not divide evenly, the last tile of a row or column is smaller, and only the scores that exist are counted.
- All three numbers are whole and at least 1. A block can be larger than $n$.

### Hints

<details>
<summary>Hint 1: which pair decides?</summary>

A tile has a first and a last query, and a first and a last key. Which query sees the most, and which key is the easiest to see? If even this pair is not allowed, no other is.

</details>

<details>
<summary>Hint 2: the other end</summary>

For a tile without a mask, look at the opposite corner: the query that sees the least, and the key that is the hardest to see.

</details>

<details>
<summary>Hint 3: counting the waste</summary>

Add up the sizes of all tiles that are computed. How many scores are really needed? The query at position $i$ needs $i + 1$ of them.

</details>

## Theory

### Two corners decide

The condition $j \le i$ gets easier with a later query and an earlier key. So the last query with the first key is the pair that is most likely allowed. If it is hidden, the whole tile is. The first query with the last key is the one that is least likely allowed. If it is fine, the whole tile is. In between, the edge of the mask runs through the tile.

### How large the waste is

With square tiles of $b \times b$ and $n$ a multiple of $b$, the edge runs through the $n / b$ tiles on the diagonal. Each of them hides $b(b-1)/2$ scores, so the waste is

$$\frac{n}{b} \cdot \frac{b(b-1)}{2} = \frac{n(b-1)}{2}$$

That grows with $n$ and not with $n^2$. At 4,096 tokens and tiles of 128, it is 260,096 scores, 3% of what is needed. Leaving the tiles behind the mask out saves almost half of the work, and the longer the text, the closer it comes to half.

## Explanation

For the query rows from `top` to `bottom` and the keys from `left` to `right`, both ends included, the two tests are `left > bottom` and `right <= top`. Taking the wrong corners is the usual mistake. A tile that is left out although its last query may look at its first key gives wrong results without any error, and only for some tokens.

Only the tiles with a `+` pay for a mask. In the others, not even the comparison is made. The kernels in PyTorch and in the FlashAttention library do the same: for `is_causal=True`, the loop over the keys ends early, at the last tile that the query block can see. If you pass the same mask as a matrix instead, the kernel cannot know its form and computes everything.

## Afterwards

<details>
<summary>Which pair of a query and a key tells you that a tile can be left out under a causal mask?</summary>

The last query of the tile and its first key. If this query may not look at this key, no query of the tile may look at any key in it.

</details>

<details>
<summary>How much of the work can a causal mask save, for a long text?</summary>

Almost half. The tiles behind the mask are left out, and only those on the edge compute something that is hidden afterwards.

</details>

<details>
<summary>Why is it better to say that a mask is causal than to pass it as a matrix?</summary>

The kernel then knows which tiles are hidden and does not compute them. A matrix can have any form, so everything is computed first.

</details>
