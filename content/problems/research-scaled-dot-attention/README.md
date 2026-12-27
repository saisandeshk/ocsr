---
name: research-scaled-dot-attention
title: "Between a lookup and an average"
tags: [transformers, attention]
difficulty: Intermediate
---

## Statement

Attention lies between two extremes. If the scores are far apart, one key takes all the weight, and you get a **lookup**: the value of the best key. If they are close together, all keys count the same, and you get the **average** of the values. What decides is the number by which the scores are divided. The paper on the transformer chose $\sqrt{d}$, and this problem lets you turn that knob.

Write `scaled_dot_product_attention(Q, K, V, scale=None)`:

$$\text{output} = \operatorname{softmax}\!\left(\frac{Q K^\top}{\text{scale}}\right) V$$

`Q` has the shape `(m, d)`, `K` is `(n, d)`, `V` is `(n, p)`, and the result is `(m, p)`. Without a `scale`, it is $\sqrt{d}$. With `scale=0` you get the limit of ever smaller scales: a pure lookup, in which the best key takes everything.

### Example

One query and three keys with the scores 2, 1 and 0. The smaller the scale, the closer the result is to the first value, and the larger, the closer to the average, 40.

```python
Q, K = np.array([[1.0]]), np.array([[2.0], [1.0], [0.0]])
V = np.array([[10.0], [20.0], [90.0]])
for scale in (0, 0.1, None, 10, 1000):
    print(scale, scaled_dot_product_attention(Q, K, V, scale).round(2))
```

```text output
0 [[10.]]
0.1 [[10.]]
None [[19.65]]
10 [[37.37]]
1000 [[39.97]]
```

### Rules

- `scale` is 0 or larger. For `scale=0`, keys with equally good scores share the weight.
- There is no `nan`, however small the scale is and however large the scores.
- No loop over the queries. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a function without a case first</summary>

Write it for `scale=None` first, with a softmax that subtracts the largest score of each row. Which axis belongs to the keys?

</details>

<details>
<summary>Hint 2: first subtract, then divide</summary>

After the largest score of a row is subtracted, every number is 0 or below. What happens to a 0 when you divide it by a tiny scale? And to the others?

</details>

<details>
<summary>Hint 3: the limit</summary>

As the scale goes to 0, the weight of the best key goes to 1. If two are equally good, each gets a half. Which array of zeros and ones do you need, and by what do you divide it?

</details>

## Theory

### Both ends

Let $m$ be the largest score of a row, and $s$ the scale. The weight of key $j$ is

$$w_j = \frac{e^{(z_j - m)/s}}{\sum_k e^{(z_k - m)/s}}$$

For $s \to \infty$ all exponents go to 0, each term becomes 1, and $w_j = 1/n$. For $s \to 0$ the exponent of the best key stays 0 and that of every other one goes to $-\infty$. Only the best ones remain, and share the weight evenly.

A lookup looks attractive, but it cannot be learned. A small change of the scores does not change which key is the best, so the gradient for query and key is 0. At the other end every key counts the same, and nothing depends on the scores either. The gradient is large in between, and $\sqrt{d}$ [keeps the scores there](seq-attention-scaled-dot-product), however long the vectors are.

## Explanation

The largest score is subtracted **before** the division. In the other order, a tiny scale can make the scores themselves infinite, and $\infty - \infty$ is `nan`. This way the best key keeps an exponent of exactly 0. The others can become $-\infty$, which `exp` turns into 0, as it should.

For `scale=0` the code computes the limit directly: 1 where the shifted score is 0, and 0 elsewhere. The sum of the row then counts how many keys share the first place.

The scale of a softmax is called its temperature. You meet it again when a language model chooses its next word: with a low temperature it takes the likeliest word, with a high one it takes almost any.

## Afterwards

<details>
<summary>What does attention become if the scores are divided by a very small number, and by a very large one?</summary>

A lookup of the best key, and a plain average of all values.

</details>

<details>
<summary>Why can a hard lookup not be learned with gradients?</summary>

A small change of the scores leaves the best key the best, so the output does not change and the gradient is 0.

</details>
