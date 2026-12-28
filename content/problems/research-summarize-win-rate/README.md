---
name: research-summarize-win-rate
title: It wins more often, or is it only longer? (win rate at equal length)
tags: [evaluation, llm, research]
difficulty: Intermediate
---

## Statement

A model is compared with its predecessor. For 1,000 questions, somebody reads both answers and says which one is better. The new one wins 59 percent, and the team is happy. Then somebody notices that its answers have become 40 percent longer. Judges like long answers, people as well as models. So how much of the 59 percent is quality?

The authors of *Learning to summarize from human feedback* (2020) asked the same about their summaries, and compared at equal length. One fits a curve that says how the chance to win depends on the lengths, and reads it where both are equally long. With $\ell_i$ as the logarithm of the length of the new answer divided by that of the old one:

$$P(\text{new wins } i) = \sigma(a + b\, \ell_i), \qquad \sigma(z) = \frac{1}{1 + e^{-z}}$$

At equal length $\ell$ is 0, and the chance is $\sigma(a)$.

Write two functions. `wins` has the shape $(N,)$: 1 if the new model has won, 0 if it has lost, and 0.5 for a tie.

- `win_rate(wins)` returns the share of the wins, in which a tie counts as half of one.
- `at_equal_length(wins, new_length, old_length)` returns the pair $(\sigma(a), b)$ for the $a$ and $b$ with the smallest loss, the mean of $-w_i \ln p_i - (1 - w_i) \ln(1 - p_i)$.

### Example

The answers of the new model are no better. They are longer, and the judge likes that.

```python
rng = np.random.default_rng(0)
old = rng.integers(50, 300, 4000)
new = old * np.exp(rng.normal(0.34, 0.5, 4000))
wins = (rng.random(4000) < 1 / (1 + np.exp(-1.1 * np.log(new / old)))).astype(float)
print("wins:", round(win_rate(wins), 3))
print("longer by", round(np.median(new / old) - 1, 2))
rate, b = at_equal_length(wins, new, old)
print("at equal length:", round(rate, 3), " b =", round(b, 2))
```

```text output
wins: 0.586
longer by 0.39
at equal length: 0.499  b = 1.09
```

### Rules

- Both lengths are arrays of numbers above 0, and not all quotients are equal. The wins and losses overlap, so the best $a$ and $b$ are finite.
- Find them to at least six digits. Newton's method needs about ten steps from $a = b = 0$. A library for logistic regression is fine if it does not add a penalty.

### Hints

<details>
<summary>Hint 1: two columns</summary>

This is a logistic regression with a column of ones, whose weight is $a$, and the column $\ell$.

</details>

<details>
<summary>Hint 2: a step of Newton's method</summary>

With the matrix $X$ of the two columns, the slope is $g = X^\top (p - w)$ and the curvature $H = X^\top \operatorname{diag}(p (1 - p))\, X$. One step goes from $\theta$ to $\theta - H^{-1} g$.

</details>

## Theory

### What the curve does

It uses *all* pairs, not only those of equal length. Pairs in which the new answer is much longer say how strongly the length counts, which is $b$. Pairs of equal length are few, and alone they would give a very uncertain number.

It assumes that the effect of the length is a straight line in the logarithm: twice as long helps as much when 100 words become 200 as when 200 become 400. One can check this by dividing the pairs into groups by $\ell$ and looking at the win rate of each.

### Is length a mistake?

A longer answer may be better *because* it says more. Then a part of the quality is taken away here. So one gives both numbers: 59 percent as they are, and 50 percent at the same length. If the second one were 55 percent, the model would be better *and* longer.

## Explanation

If a judge has such a preference and one trains a model for its praise, the model finds the preference first. Answers get longer with each round of training, and the win rate rises. In 2023, this could be seen in many public models, and the ranking *AlpacaEval* now corrects for it with a curve like this one.

A judge can like other things that have nothing to do with quality: lists, bold words, the answer that stands first. The last one is cheap to remove. One asks twice, with the answers in both orders.

The win rate itself has an error, too. With 1,000 pairs it is about 1.6 percentage points, so 51 percent says nothing yet.

## Afterwards

<details>
<summary>A model wins 59 percent of all comparisons. What should one look at before one is happy?</summary>

Whether its answers are longer. Judges prefer long answers, so one estimates the win rate at equal length as well.

</details>

<details>
<summary>How does one estimate the win rate at equal length without throwing pairs away?</summary>

With a logistic curve for the chance to win against the logarithm of the quotient of the lengths. Its value at the quotient 1 is the answer.

</details>
