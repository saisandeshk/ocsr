---
name: research-spec-residual
title: 'Speculative decoding: what to write in its place'
tags: [language-models, inference, sampling, papers]
difficulty: Intermediate
---

## Statement

In [speculative decoding](research-spec-acceptance) a small model drafts a token with the probabilities $q$, and a large one with the probabilities $p$ keeps it with $\min(1, p/q)$. When the token is thrown away, another one is drawn in its place. Not from $p$: the tokens that both models like have already had their chance in the draft and would come out too often. It is drawn from what the draft left out, the *residual distribution*:

$$r(x) = \frac{\max(p(x) - q(x),\ 0)}{\sum_y \max(p(y) - q(y),\ 0)}$$

Write `residual_distribution(p, q)`. `p` and `q` have the shape $(V,)$, with one probability for each token. The result has the same shape and adds up to 1.

```text
token        a      b      c      d
p, large    0.10   0.50   0.25   0.15
q, small    0.40   0.30   0.20   0.10
p - q      -0.30   0.20   0.05   0.05     the sum above 0 is 0.30
r            0     2/3    1/6    1/6
```

### Example

The table above. The large model likes `a` less than the small one, so after a token was thrown away `a` never comes.

```python
p = np.array([0.10, 0.50, 0.25, 0.15])
q = np.array([0.40, 0.30, 0.20, 0.10])
print(residual_distribution(p, q).round(3))
```

```text output
[0.    0.667 0.167 0.167]
```

### Rules

- If the models agree completely, nothing is left over, and the formula divides 0 by 0. No token is ever thrown away then, so the result is never used. Return a copy of `p` in this case, so that no `nan` gets into the program.
- `p` and `q` are not changed.

### Hints

<details>
<summary>Hint 1: a maximum at each place</summary>

`max(p - q, 0)` asks for one answer about a whole array. Which NumPy function compares at each place?

</details>

<details>
<summary>Hint 2: before you divide</summary>

Compute the sum once and keep it. What does it tell you when it is 0?

</details>

## Theory

### Why it comes out right

A token $x$ gets into the text in two ways. Either it was drafted and kept, which has the probability $q(x) \cdot \min(1, p(x)/q(x)) = \min(p(x), q(x))$. Or another one was thrown away, and $x$ was drawn in its place.

How often is a token thrown away? Always, except when it is kept:

$$\begin{aligned} 1 - \sum_y \min(p(y), q(y)) &= \sum_y \big(p(y) - \min(p(y), q(y))\big) \\ &= \sum_y \max(p(y) - q(y), 0) \end{aligned}$$

This is the number below the line in $r$. So it cancels, and the two ways together give

$$\min(p(x), q(x)) + \max(p(x) - q(x), 0) = p(x)$$

Whatever the small model is, each token comes out as often as the large one wants it. A bad draft costs time, never quality.

## Explanation

The tempting mistake is to draw the new token from `p`. The text looks fine and is a little wrong. In the table, `a` would come out in $0.4 \cdot \frac{0.1}{0.4} = 0.1$ of all cases from the draft and in another $0.3 \cdot 0.1 = 0.03$ in place of a token that was thrown away. The large model wants 0.10, and it gets 0.13.

With floats, two distributions that should be equal often differ in the last digits, and the sum is then something like $10^{-17}$ and not 0. The division still works. The case of a sum that is exactly 0 comes up when both models are the same one, which is the first thing that people try when they test their program.

## Afterwards

<details>
<summary>A drafted token was thrown away. From which distribution is the next one drawn?</summary>

From the positive part of $p - q$, scaled to 1: only from tokens that the large model likes more than the small one.

</details>

<details>
<summary>Why not from p, the distribution of the large model?</summary>

Tokens that both models like were already written when they were drafted and kept. From p they would get a second chance and come out too often.

</details>

<details>
<summary>What happens to the text if the small model is bad?</summary>

Nothing. More tokens are thrown away, so it takes longer, but each token still has the probability that the large model gives it.

</details>
