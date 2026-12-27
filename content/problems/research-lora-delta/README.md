---
name: research-lora-delta
title: "Squeeze a finished fine-tuning into LoRA"
tags: [fine-tuning, lora, linear-algebra, research-papers]
difficulty: Advanced
---

## Statement

Somebody has fine-tuned a model the long way, with all its weights, and now there are two files of many gigabytes that differ a little. How much of that difference fits into two [thin matrices](rl-alignment-lora-low-rank-adapters)? LoRA rests on the guess that most of it does. With the singular value decomposition you can compute the best pair of a given rank, without any training.

**Out of the thin ones.** `lora_delta(A, B, alpha, r)` returns the matrix that an adapter adds to the weights, `(out, in)`:

$$\Delta = \frac{\alpha}{r}\, B A$$

**Into the thin ones.** `extract_lora(update, r, alpha)` goes the other way. It takes a matrix `(out, in)` and returns `(A, B)`, with the shapes `(r, in)` and `(out, r)`, so that `lora_delta(A, B, alpha, r)` is as close to it as any matrix of rank `r` can be.

### Example

A difference that has the rank 1, with a little noise on it. A rank of 1 catches nearly all of it.

```python
rng = np.random.default_rng(0)
update = np.outer([1.0, 2, 3], [4.0, 0, -1, 2])
update += 0.01 * rng.normal(size=(3, 4))
A, B = extract_lora(update, r=1, alpha=16)
print(A.shape, B.shape)
print(np.linalg.norm(update).round(3))
print(np.linalg.norm(update - lora_delta(A, B, 16, 1)).round(3))
```

```text output
(1, 4) (3, 1)
17.141
0.02
```

### Rules

- `r` is at most the smaller side of the matrix.
- "Close" means the root of the sum of squared differences.
- `A` and `B` come out equally large: the sum of the squares is the same in both.
- `np.linalg.svd` is allowed. It returns the third matrix transposed already.

### Hints

<details>
<summary>Hint 1: a sum of simple matrices</summary>

The decomposition writes a matrix as a sum of matrices with rank 1, sorted by their weight, the singular values. Which of them do you keep if you may have only `r`?

</details>

<details>
<summary>Hint 2: where to put the weights</summary>

Of the kept parts there is a matrix on the left, a list of weights and a matrix on the right. An adapter has only two places. How do you give each half of a factor $\sigma$, so that the product is $\sigma$?

</details>

<details>
<summary>Hint 3: the factor of the adapter</summary>

`lora_delta` multiplies with $\alpha / r$ in the end. What do you have to do to the weights beforehand, so that it cancels?

</details>

## Theory

### Why cutting off the small ones is the best

With $M = U \Sigma V^\top$, where $U$ and $V$ have orthonormal columns, the size of a matrix depends on its singular values alone: $\|M\|^2 = \sum_i \sigma_i^2$. If you keep the first $r$, what is missing has the size

$$\|M - M_r\|^2 = \sum_{i > r} \sigma_i^2$$

The theorem of Eckart and Young says that no other matrix of rank $r$ gets closer. So the singular values tell you in advance what a rank costs, before you choose it.

## Explanation

The weights $\sigma_i\, r / \alpha$ are divided between both sides as square roots: rows of $V^\top$ and columns of $U$ are multiplied by $\sqrt{\sigma_i\, r / \alpha}$. This is how both come out equally large. If all of it went to one side, the product would be the same, but training on from there would move the two matrices at very different speeds.

`full_matrices=False` matters for real sizes. Without it, NumPy fills up the larger of the two square matrices, with columns that nobody needs.

There are tools that do exactly this with the difference of two published models. How well it works is a matter of the task. The paper on LoRA found that very small ranks did well on its tasks. If the singular values of a difference fall slowly, that one is not made for LoRA.

## Afterwards

<details>
<summary>What is the best approximation of a matrix with rank r, and how large is its error?</summary>

The first `r` parts of the singular value decomposition. The squared error is the sum of the squares of the singular values left out.

</details>

<details>
<summary>How can you turn a full fine-tuning into a LoRA adapter?</summary>

Subtract the original weights, compute the singular value decomposition of the difference, and keep the first `r` parts, their weights divided between both matrices.

</details>
