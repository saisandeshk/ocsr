---
name: research-flash-online-softmax-merge
title: A softmax that never sees all its numbers
tags: [attention, numerics, online-algorithms]
difficulty: Intermediate
---

## Statement

Attention takes a weighted mean of some values, and the weights are a softmax of scores. For a long text, there are so many scores that they do not fit into the fast memory of the processor. One would like to work block by block and forget each block afterwards. But a softmax divides by the sum over *all* scores, and to be safe it subtracts the largest of *all*. How can one begin without knowing them?

By keeping a short summary of each block, with the scores $s_i$ and the values $v_i$:

$$m = \max_i s_i, \qquad l = \sum_i e^{s_i - m}, \qquad o = \sum_i e^{s_i - m}\, v_i$$

The weighted mean of the block is $o / l$. And two summaries can be merged into the summary of both blocks, without looking at the scores again.

Write two functions.

`summary(scores, values)` takes $(N,)$ scores and $(N, D)$ values. Return the tuple `(m, l, o)`: two `float` and an array of shape $(D,)$.

`merge(a, b)` takes two such tuples and returns the summary of both blocks together.

### Example

Six scores near 1000 in two blocks. The merged result is the same as with all six at once, though the second block has much larger scores than the first one.

```python
scores = np.array([1000.0, 1001.0, 999.0, 1003.0, 1002.0, 1000.0])
values = np.arange(12.0).reshape(6, 2)
a = summary(scores[:3], values[:3])
b = summary(scores[3:], values[3:])
print(a[2] / a[1], b[2] / b[1])
m, l, o = merge(a, b)
print(m, round(l, 4), o / l)
m, l, o = summary(scores, values)
print(m, round(l, 4), o / l)
```

```text output
[1.6906042 2.6906042] [6.65946903 7.65946903]
1003.0 1.6211 [6.03590906 7.03590906]
1003.0 1.6211 [6.03590906 7.03590906]
```

### Rules

- Each block has at least one score. The blocks may have different lengths.
- The scores may be of any size. There is no overflow and no warning.
- The order of merging makes no difference, except for rounding.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: whose maximum?</summary>

The first block has subtracted $m_1$ from its scores. If the common maximum is $m$, by which factor is each of its terms wrong?

</details>

<details>
<summary>Hint 2: the size of the factor</summary>

$m$ is the larger one of $m_1$ and $m_2$. Can the factor ever be larger than 1?

</details>

## Theory

### Changing the maximum afterwards

The terms of the first block were computed with $m_1$. For the union they should have been computed with $m = \max(m_1, m_2)$. But

$$e^{s_i - m} = e^{s_i - m_1} \cdot e^{m_1 - m}$$

and the second factor is the same for every term of the block. So it can be pulled out of both sums:

$$l = e^{m_1 - m}\, l_1 + e^{m_2 - m}\, l_2, \qquad o = e^{m_1 - m}\, o_1 + e^{m_2 - m}\, o_2$$

Both exponents are at most 0, and one of them is exactly 0. Nothing can overflow. A block whose scores are far below the best one gets a factor near 0, and that is right: its weights in the softmax are near 0.

## Explanation

This is what *FlashAttention* does. For $N$ words, attention has $N^2$ scores. For 100,000 words these are 10 billion for each head. FlashAttention computes them in small tiles that fit into the fast memory on the chip, merges their summaries, and never writes the scores anywhere. The result is exact, and the memory grows with $N$ instead of $N^2$. It computes as much as before, but it is several times faster, because moving numbers takes longer than computing with them.

Since the order of merging makes no difference, several machines can work on different blocks of the text and merge at the end.

Dividing by $l$ too early is the typical mistake. The mean of two means is not the mean of all, since the blocks have different weights. Keep the sum and the total apart, and divide once at the very end. The same holds for an average over several batches or machines.

Many things have such a summary: a sum, a maximum, a mean with its count, even a variance. The median has none. For it, one has to keep all numbers.

## Afterwards

<details>
<summary>What does one have to keep of a block to merge its softmax with others?</summary>

The largest score, the sum of the exponentials, and the sum of the weighted values, both relative to this largest score.

</details>

<details>
<summary>What does FlashAttention save, and what not?</summary>

It saves memory and the time for moving numbers. It computes the same scores, and the result is exact.

</details>

<details>
<summary>Why is it wrong to merge blocks by the mean of their results?</summary>

The blocks have different weights in the softmax. Numerator and denominator have to be added separately.

</details>
