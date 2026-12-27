---
name: seq-attention-causal-mask
title: "Hide the future before the softmax"
tags: [transformers, attention]
difficulty: Beginner
---

## Statement

A model that writes text predicts each token from the ones before it. While it learns, the whole text is there, and position 3 could look at position 4 and copy the answer. So every position is allowed to see itself and what comes before, and nothing after.

[Attention](seq-attention-scaled-dot-product) adds a mask to its scores. Where the mask is $-\infty$, the weight becomes $e^{-\infty} = 0$, and where it is 0, nothing changes.

**The mask.** `build_causal_mask(seq_len)` returns an array of shape `(seq_len, seq_len)`:

$$M_{ij} = \begin{cases} 0 & j \le i \\ -\infty & j > i \end{cases}$$

**Its use.** `causal_attention(x)` lets the positions of `x` look at each other: `x` of shape `(..., T, d)` is query, key and value at once. It returns `(output, weights)`, `(..., T, d)` and `(..., T, T)`, and no position gets anything from a later one. `scaled_dot_product_attention` is there for you.

### Example

The mask for three positions, and the weights for three equal vectors. Each position shares its attention evenly among those that it may see.

```python
print(build_causal_mask(3))
output, weights = causal_attention(np.ones((3, 2)))
print(weights.round(2))
```

```text output
[[  0. -inf -inf]
 [  0.   0. -inf]
 [  0.   0.   0.]]
[[1.   0.   0.  ]
 [0.5  0.5  0.  ]
 [0.33 0.33 0.33]]
```

### Rules

- The mask holds only 0 and `-inf`. No `nan`: $0 \cdot \infty$ is one.
- The rows of the weights add up to 1.
- The output at position `i` does not depend on the vectors after `i`, not even a little. Weights that are set to 0 after the softmax do not pass.

### Hints

<details>
<summary>Hint 1: draw it</summary>

Write down the mask for four positions. Which of the two triangles has the $-\infty$? What stands on the diagonal?

</details>

<details>
<summary>Hint 2: how to fill it</summary>

`np.triu(a, k)` keeps the part of `a` from the `k`-th diagonal upward and puts 0 elsewhere. Which `k` leaves the main diagonal out? And what should `a` hold, if you do not want to multiply anything?

</details>

<details>
<summary>Hint 3: the second function</summary>

You have the mask, and attention takes one. What is `T`, if there may be other axes before it?

</details>

## Theory

### Why not set the weights to 0 afterwards

Say position 0 has the scores $z_0, z_1, z_2$, and may see only itself. If you compute the softmax first and then remove the weights of the others, what is left is

$$\frac{e^{z_0}}{e^{z_0} + e^{z_1} + e^{z_2}}$$

The scores of the future are still in the denominator. The first position cannot read the later vectors, but it can tell how well they fit, and a network finds and uses such a leak. If the scores are set to $-\infty$ before the softmax, their terms are 0 in the denominator too, and the weight is exactly 1.

## Explanation

`np.triu(np.full((T, T), -np.inf), k=1)` takes a square full of $-\infty$ and keeps what lies above the diagonal. The rest becomes 0. A more common way is `np.triu(np.ones((T, T)), k=1) * -np.inf`, and it fails: below the diagonal it computes $0 \cdot \infty$, which is `nan`. One `nan` in a row makes the whole row `nan`.

With `k=0`, the diagonal would be hidden as well. Position 0 then sees nothing at all, its scores are all $-\infty$, and the softmax gives `nan`.

A good test for a causal model is in the rules: change the last token, and look whether an earlier output moves. It finds a leak anywhere in a network, whatever its cause is.

`torch.nn.functional.scaled_dot_product_attention` has `is_causal=True` for this. With it, no mask is stored, and the fast versions do not even compute the upper triangle.

## Afterwards

<details>
<summary>Why is the mask added before the softmax, and not multiplied with the weights after it?</summary>

After the softmax, the hidden scores are part of the denominator. Every remaining weight then depends on the future, and the rows do not add up to 1.

</details>

<details>
<summary>What does position 0 see under a causal mask?</summary>

Itself alone, so its weight is 1.

</details>

<details>
<summary>How can you find out whether a network leaks the future?</summary>

Change a later token and compare the outputs at the positions before it. They have to be the same as before.

</details>
