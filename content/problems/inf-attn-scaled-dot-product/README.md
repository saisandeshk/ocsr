---
name: inf-attn-scaled-dot-product
title: "Two ways to write a mask"
tags: [attention, transformers, masking]
difficulty: Intermediate
---

## Statement

A mask says which words may be looked at, and there are two ways to write it. One is made to be added to the scores: 0 for yes and $-\infty$ for no. The other answers the question directly: 1 or `True` for yes, 0 or `False` for no. Confuse them, and no error appears. Whoever adds ones and zeros to the scores gets an attention that hides nothing.

**The translation.** `to_additive(mask)` takes a mask of ones and zeros, or of `True` and `False`, in any shape. It returns the other kind, with 0 and `-inf`.

**The attention.** `scaled_dot_product_attention(Q, K, V, mask=None)` takes a mask with 1 for yes. It returns `(output, weights)`.

| array | shape |
|---|---|
| `Q`, `K`, `V` | `(..., T_q, d_k)`, `(..., T_k, d_k)`, `(..., T_k, d_v)` |
| `mask` | fits `(..., T_q, T_k)` |
| `output`, `weights` | `(..., T_q, d_v)`, `(..., T_q, T_k)` |

There is one more case. When texts of different length are filled up at the front, the filler words see nothing at all: everything before them is filler too. Such a row of the mask holds only zeros, and its softmax would be 0 divided by 0.

### Example

Three words, and the first one is filler. Its row is all 0, and nobody gives it any weight.

```python
mask = [[0, 0, 0],
        [0, 1, 0],
        [0, 1, 1]]
print(to_additive(mask))
x = np.array([[5.0, 5], [1, 0], [0, 1]])
output, weights = scaled_dot_product_attention(x, x, x, mask)
print(weights.round(2))
print(output.round(2))
```

```text output
[[-inf -inf -inf]
 [-inf   0. -inf]
 [-inf   0.   0.]]
[[0.   0.   0.  ]
 [0.   1.   0.  ]
 [0.   0.33 0.67]]
[[0.   0.  ]
 [1.   0.  ]
 [0.33 0.67]]
```

### Rules

- The mask may be a list of lists, an array of numbers or an array of booleans.
- A query that may look at nothing gets weights of 0 and an output of 0. There is no `nan` anywhere, and no warning.
- Scores can be in the thousands. Nothing overflows.

### Hints

<details>
<summary>Hint 1: zero times infinity</summary>

`(1 - mask) * -np.inf` looks like the translation. What does NumPy give for `0 * -np.inf`? Which function chooses between two values instead of multiplying?

</details>

<details>
<summary>Hint 2: an empty row in the exponent</summary>

The largest score of a row is subtracted before the exponential. In an empty row this is $-\infty$. Which number can you take instead, so that the exponentials come out as 0?

</details>

<details>
<summary>Hint 3: an empty row in the division</summary>

Now the sum of that row is 0, and so are all its parts. By which number can you divide to leave them as they are?

</details>

## Explanation

`np.where` picks 0 or `-inf` and never multiplies one with the other. The product $0 \cdot (-\infty)$ is `nan`, and one `nan` in a score spreads through the softmax to the whole row, and with the next layer to everything.

For the empty rows, both steps need care: the maximum, which is $-\infty$, and the sum, which is 0. If you replace the `nan` at the end with `np.nan_to_num`, the numbers come out the same, but you also hide a `nan` that has another cause. And the gradient in PyTorch would be `nan` all the same, because it goes through the softmax.

Read the description of the mask whenever you use a library. PyTorch itself has both meanings: in `scaled_dot_product_attention`, `True` means that a word takes part, and in `nn.MultiheadAttention`, `True` means that it is hidden. A mask passed from one to the other turns into its opposite.

## Afterwards

<details>
<summary>Which two kinds of mask are there, and what happens if you confuse them?</summary>

One is added: 0 and $-\infty$. The other says yes or no: 1 and 0. Adding the second kind to the scores hides nothing, and there is no error.

</details>

<details>
<summary>Why is `(1 - mask) * -np.inf` not a translation?</summary>

Where the mask is 1 it computes $0 \cdot (-\infty)$, which is `nan`.

</details>

<details>
<summary>When does a row of a mask hide everything, and what goes wrong then?</summary>

With filler words at the front of a text and a causal mask. The softmax divides 0 by 0, and the `nan` spreads.

</details>
