---
name: research-lora-forward
title: "One model, another adapter for each request"
tags: [fine-tuning, lora, inference, einsum]
difficulty: Advanced
---

## Statement

A company has one large model and a thousand customers, each with a [LoRA adapter](rl-alignment-lora-low-rank-adapters) of their own. A thousand merged copies of the model would not fit anywhere. But one copy of it and a thousand pairs of thin matrices do. The requests come in mixed, and they should still be computed as one batch: the large matrix once for all, and beside it, for each row, its own adapter.

**One adapter.** `lora_forward(x, W, A, B, scale)` returns the output of a layer without a bias, for `x` of shape `(N, in)`:

$$y = x W^\top + s \cdot x A^\top B^\top$$

**Many.** `lora_forward_many(x, W, As, Bs, scales, which)` does the same with `K` adapters. Row `i` uses the one with the number `which[i]`. The number -1 means none: the row gets the plain model.

| array | shape |
|---|---|
| `x` | `(N, in)` |
| `W` | `(out, in)` |
| `As`, `Bs` | `(K, r, in)`, `(K, out, r)` |
| `scales`, `which` | `(K,)`, `(N,)`, the latter whole numbers |
| result | `(N, out)` |

### Example

The same row three times: with adapter 1, with adapter 0, and without any.

```python
x, W = np.ones((3, 2)), np.eye(2)
As = np.array([[[1.0, 0]], [[1, 1]]])
Bs = np.array([[[10.0], [0]], [[0], [100]]])
which = np.array([1, 0, -1])
print(lora_forward_many(x, W, As, Bs, np.array([1.0, 0.5]), which))
```

```text output
[[  1. 101.]
 [ 11.   1.]
 [  1.   1.]]
```

### Rules

- No loop over rows or adapters.
- `As[-1]` is the last adapter for NumPy. For you, -1 means none.
- The thin matrices are never multiplied with each other. That would give a full matrix for each row.

### Hints

<details>
<summary>Hint 1: fetch first</summary>

What does `As[which]` give, and which shape does it have? After that, each row has a matrix of its own.

</details>

<details>
<summary>Hint 2: a matrix for each row</summary>

Row `i` of `x` is a vector `(in,)`, and its matrix is `(r, in)`. `np.einsum` can say "for each `i`" by giving both the same letter and keeping it in the result.

</details>

<details>
<summary>Hint 3: none is also a number</summary>

You fetch something for the rows with -1 too, the wrong thing. With which scale does it not matter what you have fetched?

</details>

## Explanation

`x @ W.T` is one large matrix product for all requests together, the thing that a graphics card does best. Beside it, `np.einsum("nri,ni->nr", …)` leads each row down through its own matrix, and a second one leads it up again. The letter `n` stands in all places and in the result, so nothing is mixed between the rows.

For the rows without an adapter the scale is set to 0. An index of -1 does not raise an error in NumPy, it silently takes the last adapter. In a real service, one customer would get the model of another.

Fetching `As[which]` copies the matrices for each row. If many requests share an adapter, it pays to sort them and compute group by group. Servers for language models such as vLLM can work with many adapters at once in this way, and load them while they run. That is only possible because the adapters are not merged into the weights.

## Afterwards

<details>
<summary>When do you merge a LoRA adapter into the weights, and when do you keep it apart?</summary>

Merge if there is one task: the layer then costs nothing extra. Keep them apart if many adapters share one model, or if they have to be exchanged while it runs.

</details>

<details>
<summary>How do you multiply each row of a batch with a matrix of its own?</summary>

Fetch the matrices as an array `(N, r, in)` and write the product with the row index in every place: `np.einsum("nri,ni->nr", matrices, x)`.

</details>
