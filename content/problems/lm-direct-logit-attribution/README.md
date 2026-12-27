---
name: lm-direct-logit-attribution
title: "Direct logit attribution: who wrote the answer?"
tags: [interpretability, residual-stream, multi-head-attention, llm]
difficulty: Advanced
---

## Statement

The residual stream is a sum. The embedding, every attention head and every feed-forward block add a vector to it, and at the end the unembedding matrix $W_U$ multiplies this sum. So the logit of a word is a sum as well, with one term for each part of the model. You can read off who has argued for "Paris" and who for "Rome", without running the model again.

The difference between the logits of two words needs only the difference of their two columns, the direction in which the stream decides between them. $s$ is the number by which the final norm divides the stream, and $c_i$ is what part $i$ has written:

$$\text{logit}_a - \text{logit}_b = \sum_i \frac{c_i \cdot (W_U[:, a] - W_U[:, b])}{s}$$

One step is needed before that, because an attention layer writes all its heads at once: it joins their results to `z` and multiplies with the output matrix, `z @ W_O`.

- `head_outputs(z, W_O, num_heads)` takes the joined results at one position, `(H * d_head,)`, and the matrix `(H * d_head, d)`. It returns what each head has written into the stream, `(H, d)`.
- `direct_logit_attribution(components, W_U, correct, wrong, scale)` takes what `N` parts have written, `(N, d)`, the matrix `(d, V)`, two word ids and $s$. It returns the terms of the sum, `(N,)`.

### Example

The embedding and two heads write into a stream of two numbers. Head 0 speaks for word 0, and head 1 against it. The terms add up to the difference of the logits that the model computes.

```python
z = np.array([2.0, 3.0])
W_O = np.array([[1.0, 0.0], [-1.0, 1.0]])
heads = head_outputs(z, W_O, num_heads=2)
print(heads)
components = np.vstack([[5.0, 0.0], heads])
stream = components.sum(axis=0)
scale = np.sqrt(np.mean(stream**2))
W_U = np.array([[1.0, 0.0, 0.5], [0.0, 1.0, 0.5]])
terms = direct_logit_attribution(components, W_U, 0, 1, scale)
print(terms.round(2), terms.sum().round(2))
logits = stream / scale @ W_U
print((logits[0] - logits[1]).round(2))
```

```text output
[[ 2.  0.]
 [-3.  3.]]
[ 1.41  0.57 -1.7 ] 0.28
0.28
```

### Rules

- The outputs of the heads add up to `z @ W_O`.
- `scale` is one number for all parts, computed from the whole stream.
- No loops. What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: which rows belong to a head</summary>

In `z @ W_O`, each number of `z` multiplies one row of `W_O`. Which rows does head 0 use, and which head 1?

</details>

<details>
<summary>Hint 2: cut both the same way</summary>

With `z` as `(H, d_head)` and `W_O` as `(H, d_head, d)`, each head has its own small vector and matrix. Along which axis do you sum?

</details>

<details>
<summary>Hint 3: one direction</summary>

You do not need the logits of all words. Compute one vector `(d,)` from `W_U` first. What does each part have to be multiplied with?

</details>

## Theory

### Why the scale is frozen

All steps from the parts to the logits are sums and products with fixed matrices, except one: the final norm divides by a number that depends on the whole stream. If you normalized each part by itself, every part would be made equally large, and the terms would no longer add up to anything.

So $s$ is taken from the real run and treated as fixed. The answer to "how much has head 1 contributed?" is then exact as a share of the sum. It is not exact as an answer to "what if head 1 were missing?", since the stream would have another length then, and later layers would have seen something else.

## Explanation

The reshape does the main work. `W_O` looks like one matrix that mixes all heads, but its rows fall into blocks, and each head only touches its own. That is why the output of an attention layer can be taken apart at all.

What the method sees is the direct way from a part to the output. A head in an early layer may write nothing that points to a word, and still be needed, because later heads read what it wrote. Such a head has a term near 0. [Activation patching](lm-activation-patching) finds it.

A gain in the final norm is a fixed product and fits in without trouble: multiply the rows of `W_U` by it before you start. With LayerNorm, the mean of each part is subtracted from it as well.

TransformerLens does this with `cache.decompose_resid()` and `cache.stack_head_results()`, and `cache.apply_ln_to_stack()` divides by the frozen scale. Its name for the method is direct logit attribution too.

## Afterwards

<details>
<summary>Why can a logit be split into contributions of heads and blocks?</summary>

Every part adds its output to the stream, and the unembedding is linear. The product with a sum is the sum of the products.

</details>

<details>
<summary>What about the final norm, which is not linear?</summary>

Its scale is taken from the real run and held fixed for all parts. Then only a division by one number remains.

</details>

<details>
<summary>A head has a direct contribution of 0. Can it be removed without harm?</summary>

Not necessarily. Later layers may read what it writes. Only its direct way to the output is 0.

</details>
