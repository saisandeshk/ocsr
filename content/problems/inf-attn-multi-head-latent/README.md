---
name: inf-attn-multi-head-latent
title: "Latent attention: store a summary, never the keys"
tags: [attention, transformers, inference, kv-cache]
difficulty: Advanced
---

## Statement

While a model writes, it stores the keys and values of every word so far. DeepSeek-V2 stores something smaller: one short vector for each word, its latent, from which the keys and values of all heads can be computed. With 128 heads of width 128, that is 576 numbers for a word and layer instead of 32 768. And there is a second trick: with the brackets in the right place, the keys never have to be computed at all.

With `H` heads of width $w = d / H$ and latents of `r` numbers:

$$C = X W_{DKV} \qquad K = C\, W_{UK} \qquad V = C\, W_{UV} \qquad Q = X W_Q$$

| array | shape |
|---|---|
| `X` | `(T, d)` |
| `W_DKV` | `(d, r)`, down to the latent |
| `W_UK`, `W_UV` | `(r, d)`, up to the keys and values of all heads |
| `W_Q`, `W_O` | `(d, d)` |

**The layer.** `multi_head_latent_attention(X, W_Q, W_DKV, W_UK, W_UV, W_O, n_heads, mask=None)` returns `(output, C)`: the output `(T, d)` and what would be stored, `(T, r)`. Apart from the way to `K` and `V` it is [ordinary attention](inf-attn-multi-head) with several heads. The mask `(T, T)` says 1 where a word may look.

**One step while writing.** `attend_from_latents(x, C, W_Q, W_UK, W_UV, W_O, n_heads)` returns the output `(d,)` for the newest word `x`, `(d,)`. The store `C`, `(T, r)`, holds the latents of all words, that of `x` included.

[`scaled_dot_product_attention(Q, K, V, mask)`](inf-attn-scaled-dot-product) is there for you.

### Example

Latents of 2 numbers for vectors of 8. The step gives the same as the last row of the layer.

```python
rng = np.random.default_rng(0)
X, W_Q, W_O = rng.normal(size=(5, 8)), *rng.normal(size=(2, 8, 8))
W_DKV, W_UK, W_UV = rng.normal(size=(8, 2)), *rng.normal(size=(2, 2, 8))
output, C = multi_head_latent_attention(X, W_Q, W_DKV, W_UK, W_UV, W_O, 4)
print(C.shape)
print(output[-1].round(3))
print(attend_from_latents(X[-1], C, W_Q, W_UK, W_UV, W_O, 4).round(3))
```

```text output
(5, 2)
[-1.408  3.86  -0.687  8.425 -7.455 -1.769  2.812  1.322]
[-1.408  3.86  -0.687  8.425 -7.455 -1.769  2.812  1.322]
```

### Rules

- `attend_from_latents` never builds the keys or values of all words. That would be an array with `T * d` numbers, and a test measures the memory.
- The scores are divided by $\sqrt w$, the width of a head, also in the step.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the layer</summary>

Only the origin of `K` and `V` is new. Once you have them with the shape `(T, d)`, cut all three into heads as always.

</details>

<details>
<summary>Hint 2: move the brackets</summary>

For one head with the query $q$, the scores are $q\,(C\,U)^\top$, with $U$ the columns of $W_{UK}$ that belong to this head. Write out the transposed product. Which part can be computed first, and how small is it?

</details>

<details>
<summary>Hint 3: the same at the other end</summary>

The result of a head is $a\,(C\,U')$, with the weights $a$ and the columns $U'$ of $W_{UV}$. What do you multiply first, so that the long axis disappears at once?

</details>

## Theory

### The product does not care about brackets

For one head, with $U_k$ and $U_v$ of shape `(r, w)`:

$$q\,(C\,U_k)^\top = q\,(U_k^\top C^\top) = (q\,U_k^\top)\,C^\top \qquad\qquad a\,(C\,U_v) = (a\,C)\,U_v$$

On the left side, the keys of all $T$ words are computed. On the right side, the query goes down into the space of the latents, `(r,)`, and is compared there with what is stored. The weighted mean is taken over the latents too, and only this one vector goes up. The numbers are the same, and the arrays along the text have the width `r` instead of `d`.

## Explanation

The layer first makes `C`, then goes on as always. Since $K = X (W_{DKV} W_{UK})$, it can compute exactly what an ordinary layer could whose matrix for the keys has rank `r` at most. That is the price: keys and values come from the same `r` numbers.

This is another way to save than in [grouped attention](inf-attn-grouped-query). There, heads share keys. Here, each head has keys of its own, and the compression lies in what is stored.

In the step, the matrices are cut into heads and not the vectors: `W_UK` has the shape `(r, H, w)` then, and each head sends its query down with its own part. In DeepSeek's paper this is called absorbing: $W_Q$ and $W_{UK}^\top$ of a head can even be multiplied once and for all.

Left out here is the position. [RoPE](seq-embeddings-rope) turns the keys, depending on the word, and then the brackets can no longer be moved. DeepSeek therefore keeps a small extra key of 64 numbers for the position alone. With the 512 of the latent this makes the 576.

## Afterwards

<details>
<summary>What does multi-head latent attention store for each word?</summary>

One short vector, the latent. The keys and values of all heads are linear functions of it.

</details>

<details>
<summary>How can you compute the scores without expanding the keys?</summary>

Move the brackets: $q\,(C U)^\top = (q\,U^\top)\,C^\top$. The query goes down to the latent space and is compared with the store there.

</details>

<details>
<summary>What is the difference to grouped-query attention?</summary>

There, heads share the same keys and values. Here, each head has its own, computed from a common small vector.

</details>
