---
name: research-residual-gradient
title: Fifty blocks add up
tags: [transformers, initialization, statistics]
difficulty: Intermediate
---

## Statement

A transformer never replaces a word's vector. Every block looks at it and [adds something](txf-block-residual-connection). After fifty blocks, the vector is the sum of the first one and fifty additions. At the start of the training, all of these are random. How large does the sum get, and is that a problem?

Take a network without any training. Block $l$ brings the vector to size 1 first, multiplies it with a matrix and adds the result, times a *scale* $s$:

$$h_l = h_{l-1} + s \cdot W_l\, \frac{h_{l-1}}{\text{rms}(h_{l-1})} \qquad\qquad \text{rms}(h) = \sqrt{\frac1d \sum_i h_i^2}$$

- `sizes(x, matrices, scale)` sends a vector $(d,)$ through all $L$ blocks and returns the size, $\text{rms}(h)$, at the start and after each block, $(L + 1,)$.
- `expected_sizes(blocks, scale)` returns what comes out on average, without any matrix, for $L$ blocks, $(L + 1,)$. The vector begins with size 1, and the entries of all matrices are drawn from a normal distribution with the variance $\frac1d$. Then every addition has the size `scale`, and its direction has nothing to do with the vector that it is added to.
- `scale_for(blocks, growth)` returns the scale with which the size grows by exactly this factor over all blocks, on average. `growth` is above 1.

### Example

Forty-eight blocks with 1,000 numbers. Without a scale, the vector becomes seven times as large. With the right one, it grows by the factor $\sqrt 2$, for any number of blocks.

```python
rng = np.random.default_rng(0)
d, L = 1000, 48
matrices = rng.normal(0, d**-0.5, size=(L, d, d))
x = rng.normal(size=d)
x /= np.sqrt(np.mean(x**2))
for scale in (1.0, scale_for(L, growth=2**0.5)):
    print(f"scale {scale:.3f}, after 0, 12 and 48 blocks:")
    for s in (sizes(x, matrices, scale), expected_sizes(L, scale)):
        print("  ", s[[0, 12, 48]].round(2))
```

```text output
scale 1.000, after 0, 12 and 48 blocks:
   [1.   3.77 6.91]
   [1.   3.61 7.  ]
scale 0.144, after 0, 12 and 48 blocks:
   [1.   1.12 1.4 ]
   [1.   1.12 1.41]
```

### Rules

- `matrices` is $(L, d, d)$, and block $l$ computes $W_l$ times a column vector.
- $x$ is never all zeros.
- `x` and `matrices` are not changed.

### Hints

<details>
<summary>Hint 1: two directions that have nothing to do with each other</summary>

In a space with many dimensions, two random directions are nearly perpendicular. How long is the sum of two perpendicular vectors? Think of a right triangle.

</details>

<details>
<summary>Hint 2: squares add up</summary>

If each addition has the size $s$ and is perpendicular to what is there, the *square* of the size grows by $s^2$ in every block. What is it after $l$ blocks?

</details>

## Theory

### Growth like a root

The square of a sum is $\lVert a + b \rVert^2 = \lVert a \rVert^2 + 2\, a \cdot b + \lVert b \rVert^2$. For directions that have nothing to do with each other, the middle term is 0 on average. So squares add up, and after $l$ blocks the size is

$$\sqrt{1 + l\, s^2}$$

That is a drunkard's walk: after 48 steps in random directions, he is 7 steps away and not 48. Without a residual connection, sizes would be *multiplied* from layer to layer, and grow or shrink exponentially. This growth is harmless in comparison. It is still not wanted: the first blocks would have a large effect on the vector, and the last ones nearly none, since they add the same amount to something seven times as large.

### The scale of GPT-2

With $s = \frac{1}{\sqrt L}$, all additions together have the same size as the vector at the start, whatever the depth. GPT-2 does this at the initialization: the last matrix of each addition is multiplied by $\frac{1}{\sqrt{2 L}}$, because each block of a transformer adds twice, once from attention and once from the feed-forward layer.

## Explanation

The scale is only a start. The network learns the matrices, and the additions soon point in directions that belong together. But a good start decides whether a deep network begins to learn at all.

Bringing the vector to size 1 *before* each block is what makes this so orderly: no matter how large the vector has become, every addition has the same size. It is the [pre-norm](txf-modern-pre-norm-vs-post-norm) arrangement that nearly all models use now. The vector itself is only brought to size 1 at the very end, before the output.

The same sum runs backwards for the gradients. Each block adds something to them, and the identity carries them along unchanged. So the first layer hears about the error at all.

## Afterwards

<details>
<summary>How does the size of a vector grow through L residual blocks that add random vectors of the same size?</summary>

Like the root of L. Random directions are nearly perpendicular, so the squares add up.

</details>

<details>
<summary>Why does GPT-2 scale the additions of its blocks by one over the root of their number?</summary>

Then all of them together are as large as the vector at the start, for any depth. The late blocks matter as much as the early ones.

</details>
