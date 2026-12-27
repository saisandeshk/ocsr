---
name: inf-attn-multi-head
title: "A whole attention layer, as GPT-2 stores it"
tags: [attention, transformers, llm]
difficulty: Intermediate
---

## Statement

An attention layer consists of four matrices. Three of them turn the same text into queries, keys and values, and the fourth mixes what the heads bring back. With them you can compute what a layer of a finished model computes. In the file of GPT-2, the first three are packed into one matrix, side by side.

```text
packed   (d, 3 d)    |  W_Q  |  W_K  |  W_V  |      each part (d, d)
W_Q      (d, d)      | h0 | h1 | h2 | h3 |          each part (d, d / H)
```

**The unpacking.** `unpack_qkv(packed)` takes `(d, 3 * d)` and returns `W_Q`, `W_K` and `W_V`, `(d, d)` each.

**The layer.** `multi_head_attention(X, W_Q, W_K, W_V, W_O, n_heads, mask=None)` takes a text `X` of shape `(T, d)` and returns the same shape:

$$Q = X W_Q \qquad K = X W_K \qquad V = X W_V$$

Each of the three is cut into `H` heads of $d / H$ neighboring numbers. Every head attends for itself. Then the results are put side by side again, `(T, d)`, and multiplied by $W_O$ from the right.

[`scaled_dot_product_attention(Q, K, V, mask)`](inf-attn-scaled-dot-product) is there for you. It takes any number of axes in front. Its mask says 1 where a word may look and 0 where it may not, and so does the mask of the layer, `(T, T)`.

### Example

Two words with 4 numbers and two heads. The first head looks for its own kind, and the second one does the opposite because its queries have the other sign. With identity matrices for the rest, you can see in the result what each head brought: two numbers from the first one, two from the second.

```python
X = np.array([[4.0, 0, 4, 0], [0, 4, 0, 4]])
I = np.eye(4)
W_Q = np.diag([1.0, 1, -1, -1])
print(multi_head_attention(X, W_Q, I, I, I, 2).round(2))
W_Q2, W_K, W_V = unpack_qkv(np.hstack([W_Q, I, 2 * I]))
print(multi_head_attention(X, W_Q2, W_K, W_V, I, 2).round(2))
```

```text output
[[4. 0. 0. 4.]
 [0. 4. 4. 0.]]
[[8. 0. 0. 8.]
 [0. 8. 8. 0.]]
```

### Rules

- `n_heads` divides `d`. The scores of a head are divided by the root of **its** width, $d / H$.
- The mask is the same for all heads.
- No loop over the heads.

### Hints

<details>
<summary>Hint 1: which axis belongs where</summary>

The attention function works on the last two axes, word and number. Where does the axis of the heads have to stand so that it attends for each of them?

</details>

<details>
<summary>Hint 2: cut, then swap</summary>

First cut the last axis into two: which head, which number. Only then move the axis of the heads. If you ask `reshape` for the final shape at once, it mixes numbers of different words.

</details>

<details>
<summary>Hint 3: the way back</summary>

Do the two steps in reverse, in reverse order. The result has as many numbers for each word as `X`.

</details>

## Theory

### Why one large matrix does the work of all heads

A head of its own would have a matrix of shape `(d, d / H)`. If you put the matrices of all heads side by side, you get `(d, d)`, and $X W_Q$ holds the queries of all heads side by side. That is why cutting the last axis afterwards gives each head exactly what its own matrix would have given. One product is faster than `H` small ones.

## Explanation

The same small function cuts queries, keys and values. The text is `(T, d)`, cut it is `(T, H, d / H)`, and after swapping `(H, T, d / H)`. From there on, the heads are an axis like that of a batch, and nothing in the attention has to know about them.

GPT-2 multiplies the text once with the packed matrix and cuts the result into three, which comes to the same. Its weights have inputs as rows, as here. A `nn.Linear` in PyTorch stores the transposed matrix, outputs as rows. When weights are moved from one to the other, this is the place where a layer without any error message computes nonsense: the four matrices are square, so both ways round fit.

A real layer has a bias for each of the four products. It is left out here.

## Afterwards

<details>
<summary>Which matrices does an attention layer have, and which shapes?</summary>

$W_Q$, $W_K$ and $W_V$ for queries, keys and values, and $W_O$ for mixing the heads at the end. With vectors of `d` numbers they are all `(d, d)`.

</details>

<details>
<summary>Why does one matrix (d, d) replace the matrices of all heads?</summary>

Side by side, the matrices `(d, d / H)` of the heads are one matrix `(d, d)`. The product then holds the results of all heads side by side.

</details>

<details>
<summary>You load weights from one program into another, the shapes fit, and the output is nonsense. What do you check first?</summary>

Whether the rows of the matrices are inputs or outputs. A square matrix fits both ways.

</details>
