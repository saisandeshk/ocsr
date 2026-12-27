---
name: seq-attention-mha-split-heads
title: "Several heads: cut the vector, not the text"
tags: [transformers, attention]
difficulty: Intermediate
---

## Statement

One attention gives each position one set of weights. But a word may want its verb for one reason and its adjective for another. Multi-head attention cuts every vector into `H` equal parts and lets each part attend on its own. These are the heads. Together they cost about as much as one attention with the whole vector.

**The cut.** `split_heads(x, num_heads)` takes `x` of shape `(B, T, D)` and returns `(B, H, T, D / H)`. Head 0 gets the first `D / H` numbers of every position, head 1 the next ones, and so on.

```text
one position, D = 6, H = 3          x[b, t] = [a b | c d | e f]
                                               head0 head1 head2
```

**The attention.** `multi_head_attention_per_head(query, key, value, num_heads, mask=None)` cuts all three, `(B, T, D)` each, and lets every head attend. It returns `(output, weights)` with the shapes `(B, H, T_q, D / H)` and `(B, H, T_q, T_k)`. `scaled_dot_product_attention` is there for you, and computes all heads at once.

### Example

One text of two positions with four numbers each, cut for two heads. Head 0 sees the first half of both positions.

```python
x = np.array([[[1, 2, 3, 4],
               [5, 6, 7, 8]]])
heads = split_heads(x, 2)
print(heads.shape)
print(heads[0, 0])
print(heads[0, 1])
```

```text output
(1, 2, 2, 2)
[[1 2]
 [5 6]]
[[3 4]
 [7 8]]
```

### Rules

- If `D` cannot be divided by `num_heads`, raise a `ValueError`.
- The mask fits `(B, H, T_q, T_k)`. One of shape `(T_q, T_k)` counts for all texts and all heads.
- The query may have another number of positions than key and value.
- No loop over the heads.

### Hints

<details>
<summary>Hint 1: two steps, not one</summary>

`x.reshape(B, H, T, D // H)` has the right shape and the wrong content. Try it with the example. Whose numbers does head 0 get?

</details>

<details>
<summary>Hint 2: cut where the numbers lie side by side</summary>

`reshape` can cut an axis into two neighboring ones. The `D` numbers of a position lie side by side in the last axis. Cut that one first. Which shape do you have then, and which two axes have to change places?

</details>

<details>
<summary>Hint 3: the heads are a batch</summary>

After the cut, the last two axes are positions and numbers, as attention wants them. Everything before counts as a batch.

</details>

## Explanation

`reshape` never moves a number. It reads them in order and draws new borders. So the last axis has to be cut while its numbers still lie side by side: `(B, T, D)` becomes `(B, T, H, D / H)`. Then `transpose` brings the heads before the positions.

The direct way, `x.reshape(B, H, T, D // H)`, runs without a complaint. For the example, head 0 gets `[1 2]` and `[3 4]`: both halves of the first position, and nothing of the second. The network even learns with it, only worse, because every head sees pieces of a few positions instead of all of them.

After that nothing is left to do. Attention works on the last two axes, and to it the heads are one more axis of a batch. The scores are divided by $\sqrt{D / H}$ on their own, because that is the length of the vectors that it gets.

In a real layer, query, key and value go through a linear layer each before they are cut. That is where the heads get different things to look at. Here the cut is on its own, because it is the step that goes wrong.

## Afterwards

<details>
<summary>Why is `x.reshape(B, H, T, D // H)` wrong, although the shape is right?</summary>

`reshape` keeps the order of the numbers, so a head would get all parts of the first positions instead of one part of every position. Cut the last axis first, then exchange two axes.

</details>

<details>
<summary>Do more heads cost more?</summary>

Hardly. `H` heads work with vectors of length `D / H`, so the products cost the same in total. There are `H` times as many weights to hold.

</details>

<details>
<summary>By what are the scores of a head divided?</summary>

By $\sqrt{D / H}$, the square root of the length of its own vectors.

</details>
