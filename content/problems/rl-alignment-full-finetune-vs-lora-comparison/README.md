---
name: rl-alignment-full-finetune-vs-lora-comparison
title: Fifty specialists in one batch
tags: [fine-tuning, serving, low-rank]
difficulty: Advanced
---

## Statement

A company has fine-tuned a model for fifty customers. As fifty full models, they would need fifty cards. With [LoRA](rl-alignment-lora-low-rank-adapters), all of them share the same frozen matrix, and each customer has two thin matrices of their own. All fifty fit onto one card. And the requests of different customers can even go through the model *in the same batch*, if the layer is written for it.

One layer has the frozen matrix `W`, $(\text{out}, \text{in})$, and $K$ adapters with the rank $r$, stacked in arrays: `A` is $(K, r, \text{in})$, `B` is $(K, \text{out}, r)$, and `scale` is $(K,)$. Row $i$ of the batch belongs to the adapter `which[i]`, or to none if that is $-1$. Its result is

$$y_i = W x_i + s_k\, B_k A_k x_i \qquad k = \text{which}_i$$

- `mixed_batch(x, which, W, A, B, scale)` returns the results for the whole batch, $(N, \text{out})$, for `x` $(N, \text{in})$.
- `merged(k, W, A, B, scale)` returns the full matrix of one customer, $W + s_k B_k A_k$. With it, a card that serves only this customer needs no extra work at all.
- `rows_to_merge(shape, rank, rows)` answers when merging pays off: it returns `True` if computing the full matrix of an adapter takes *fewer* multiplications than using the thin matrices for so many rows. `shape` is `(out, in)`.

### Example

Four requests: two for the first customer, one for the second and one for the plain model.

```python
rng = np.random.default_rng(0)
W, x, scale = rng.normal(size=(5, 6)), rng.normal(size=(4, 6)), np.array([0.5, 2.0])
A, B = rng.normal(size=(2, 2, 6)), rng.normal(size=(2, 5, 2))
y = mixed_batch(x, np.array([0, 1, -1, 0]), W, A, B, scale)
alone = merged(1, W, A, B, scale) @ x[1]
print(y.shape, np.allclose(y[1], alone), np.allclose(y[2], W @ x[2]))
print([rows_to_merge((4096, 4096), 8, rows) for rows in (1000, 5000)])
```

```text output
(4, 5) True True
[False, True]
```

### Rules

- The product with `W` is computed once, for all rows together.
- No loop over the rows. A loop over the adapters is allowed, but not needed.
- A matrix product $(a, b) \cdot (b, c)$ takes $abc$ multiplications. The scale does not count.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a pair for each row</summary>

`A[which]` has the shape $(N, r, \text{in})$: for each row, the thin matrix that belongs to it. What does `which == -1` pick there, and how can you take its effect away again?

</details>

<details>
<summary>Hint 2: many small products at once</summary>

`np.einsum("nri,ni->nr", ...)` multiplies each row with its own matrix. Or give the rows an axis of length 1, so that `@` sees $N$ small matrix products.

</details>

<details>
<summary>Hint 3: two costs</summary>

Merging needs $B A$ once. Using the thin matrices takes $r \cdot \text{in}$ and then $\text{out} \cdot r$ multiplications for each row.

</details>

## Theory

### What is shared

The frozen matrix does nearly all of the work, and it is the same for everybody. So the batch goes through it as a whole. Only the thin part differs from row to row, and with a rank of 8 it is less than a hundredth of the work. That is why the mix costs hardly more than a batch for one customer.

A server that did it the simple way, one customer after the other, would have batches of one or two rows most of the time, and use a small part of the card.

### Merge or keep apart?

Merged, a customer's model is a plain matrix, as fast as the original. But it takes the full memory, and it serves only this customer. The merging costs $\text{out} \cdot r \cdot \text{in}$ multiplications, the thin matrices $r(\text{in} + \text{out})$ for each row. So it pays off after

$$\frac{\text{out} \cdot \text{in}}{\text{in} + \text{out}}$$

rows, whatever the rank is. For a matrix of 4096 by 4096, that is 2,048 rows: a single long text.

## Explanation

`which == -1` as an index means the *last* adapter in NumPy. Nothing fails, and the rows without an adapter get that of customer fifty. The rows have to be set to a scale of 0 or masked. This kind of mistake is worse than a crash: a customer's private adapter would speak to strangers.

If adapters have different ranks, one fills the smaller ones up with zeros to the largest rank. Then they fit into the same arrays.

Hundreds of adapters need not all be on the card. They are small, so a server keeps them in main memory and brings those that are asked for.

## Afterwards

<details>
<summary>How can requests for different fine-tuned models share a batch?</summary>

With LoRA, they share the large frozen matrix, which does nearly all of the work. Only the two thin matrices differ from row to row.

</details>

<details>
<summary>When is it better to add the two thin matrices to the full one?</summary>

If the model serves only this task, for more than a few thousand tokens. Then there is no extra work. For many tasks at once, one keeps them apart.

</details>
