---
name: lm-min-p-sampling
title: Measured against the best (min-p)
tags: [language-models, sampling, min-p]
difficulty: Beginner
---

## Statement

[Top-p](lm-top-p-nucleus-sampling) keeps a share of the probability, and the size of the list follows from it. When the model is unsure, or the temperature is high, that share is spread over hundreds of tokens, and most of them are bad.

*Min-p* asks something else: how does a token compare with the best one? With `min_p = 0.1`, every token is kept that is at least a tenth as likely as the favorite.

Write `min_p_filter(probs, min_p)`. A token $i$ stays when

$$p_i \ge \text{min\_p} \cdot \max_j p_j$$

The others get 0, and what is left is scaled so that it adds up to 1. `probs` has the shape $(V,)$ for one text, or $(B, V)$ for a batch of $B$ texts, one row for each. The result has the same shape.

### Example

Two texts at once. In the first, the best token has 0.8, so the bar lies at 0.08. In the second it has 0.3, and the bar at 0.03.

```python
probs = np.array([[0.8, 0.1, 0.06, 0.04], [0.3, 0.3, 0.25, 0.15]])
print(min_p_filter(probs, 0.1).round(3))
```

```text output
[[0.889 0.111 0.    0.   ]
 [0.3   0.3   0.25  0.15 ]]
```

### Rules

- Each row of a batch is measured by its own best token, and each adds up to 1 at the end.
- A token exactly at the bar is kept. `min_p` lies between 0 and 1. At 0 everything stays, at 1 only the best and those that are equal to it.
- `probs` is not changed.

### Hints

<details>
<summary>Hint 1: one bar for each row</summary>

`probs.max()` is the best token of the whole batch. Which argument gives the best one of each row?

</details>

<details>
<summary>Hint 2: shapes that fit</summary>

The largest value of each row has the shape $(B,)$, and it does not line up with $(B, V)$. With `keepdims=True` it is $(B, 1)$ and works for both shapes of `probs`. You need the same when you divide by the sum.

</details>

<details>
<summary>Hint 3: keep or 0</summary>

`np.where(condition, a, b)` takes `a` where the condition holds and `b` elsewhere, and makes a new array.

</details>

## Theory

### In scores it is a distance

The probabilities come from scores by a softmax, so $p_i / p_{\max} = e^{z_i - z_{\max}}$. The condition says

$$z_i \ge z_{\max} + \ln(\text{min\_p})$$

With `min_p = 0.1`, the logarithm is $-2.3$: every token stays whose score is at most 2.3 below the best one. How many tokens there are behind it plays no role.

### What happens at a high temperature

Take three good tokens with the scores 10, 9 and 8, and 997 bad ones that all have 2. At temperature 1, the three good ones have 82% of the probability, and at temperature 2 only 10%: each bad one is unlikely, but together they are many. Top-p with 0.9 keeps 890 tokens then, nearly all of them bad. Min-p with 0.1 keeps the three, at both temperatures.

## Explanation

It takes one comparison and one division, with no sorting. `keepdims=True` leaves the last axis in place with the length 1, so the bar of each row is compared with its own row, and the function does not have to ask which shape it got.

With the largest value of the whole batch, one text that is sure of itself would raise the bar for all others. In the second row of the example nothing is near 0.8, and with a higher `min_p` such a row could lose all of its tokens and turn into `nan`.

Libraries such as vLLM, llama.cpp and Hugging Face have it as `min_p`, applied after the temperature. The paper that proposed it reports better text at high temperatures than top-p gives. A later study went through the same data and found no clear advantage. It is a cheap filter with a rule that one can explain, and no miracle.

## Afterwards

<details>
<summary>Which tokens does min-p with 0.1 keep?</summary>

Those that are at least a tenth as likely as the most likely token.

</details>

<details>
<summary>Why does top-p let in many bad tokens at a high temperature, and min-p does not?</summary>

The heat moves probability to the many unlikely tokens, and top-p needs them to reach its share. Min-p compares each one with the best token, and how many there are does not count.

</details>

<details>
<summary>What does keepdims=True do when you take the maximum of each row?</summary>

The result keeps an axis of length 1, $(B, 1)$ in place of $(B,)$, so it lines up with the rows it came from.

</details>
