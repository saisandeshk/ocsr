---
name: problem-192-temperature-sampling
title: The temperature
tags: [language-models, sampling, softmax]
difficulty: Beginner
---

## Statement

A language model gives every token a score, its logit. Softmax turns the scores into probabilities, and the next token is drawn by them. Between the two stands one division that sets the mood of the text: all logits are divided by the same number, the *temperature* $T$. Below 1, the differences grow, and the model takes its favorite almost every time. Above 1, they shrink, and unlikely tokens get their chance.

Write `solve(logits, temperature)`. It returns the probabilities as an array:

$$p_i = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}$$

`logits` is a list or an array with one score $z_i$ for each of the $V$ tokens. The result has the shape $(V,)$.

### Example

The same three scores at three temperatures. The order of the tokens never changes, only how far they are apart.

```python
for t in (0.5, 1.0, 2.0):
    print(t, solve([2.0, 1.0, 0.0], t).round(3))
```

```text output
0.5 [0.867 0.117 0.016]
1.0 [0.665 0.245 0.09 ]
2.0 [0.506 0.307 0.186]
```

### Rules

- The function works for scores of any size. Scores of 1000 or a temperature of 0.001 lead to no `inf` and no `nan`.
- At temperature 0, where the formula divides by zero, the largest score gets the probability 1 and all others get 0. If several scores are the largest, the first of them gets it. The temperature is never below 0.
- The logits may be whole numbers, and they are not changed.

### Hints

<details>
<summary>Hint 1: which number gets too large</summary>

`np.exp(710)` is already infinite. A score of 100 at a temperature of 0.1 asks for `np.exp(1000)`. Look at the formula: which of its numbers can become too large, and which only very small?

</details>

<details>
<summary>Hint 2: what softmax does not notice</summary>

Subtract the same number from all scores, and every $e^{z_i / T}$ is divided by the same factor, which cancels. Which number would you subtract, so that no exponent is above 0?

</details>

<details>
<summary>Hint 3: the case of its own</summary>

Zero needs no softmax at all. Make an array of zeros and put a 1 where `np.argmax` points. It gives the first one among equals.

</details>

## Theory

### What it does to the odds

Take two tokens and look at how many times more likely one is than the other:

$$\frac{p_i}{p_j} = e^{(z_i - z_j)/T} = \left(e^{z_i - z_j}\right)^{1/T}$$

In the brackets stand the odds at temperature 1. The temperature raises them to the power $1/T$. At $T = 0.5$ the odds are squared: 3 to 1 becomes 9 to 1. At $T = 2$ it is their root: 9 to 1 becomes 3 to 1. Odds above 1 stay above 1 whatever $T$ is, so the favorite stays the favorite.

### The two ends

When $T$ goes towards 0, all odds grow without limit, and only the largest score is left. This is *greedy* decoding: the same text every time. When $T$ grows without limit, all odds go towards 1 to 1, and every token is as likely as any other, which gives noise. Useful text lies between about 0.2 and 1.2, low for facts and code, higher for stories.

## Explanation

Subtracting the largest score first makes every exponent 0 or less. Then $e^x$ lies between 0 and 1: the largest term is exactly 1, so the sum is never 0, and nothing can overflow. Very small terms become 0, which is right to 16 digits.

The order of the two steps matters less than it seems. You can subtract before you divide or after it, since $(z_i - m)/T = z_i/T - m/T$. What does not work is to compute the plain softmax first and to divide the probabilities by $T$: that factor cancels, and nothing happens.

Interfaces to language models accept `temperature=0` and take the most likely token in that case, as you do here. PyTorch has no function for it: people write `torch.softmax(logits / temperature, dim=-1)` and treat 0 separately.

## Afterwards

<details>
<summary>One token is 4 times as likely as another at temperature 1. How is it at temperature 0.5, and at 2?</summary>

16 times at 0.5 and 2 times at 2. The odds are raised to the power $1/T$.

</details>

<details>
<summary>Can a higher temperature make another token the most likely one?</summary>

No. Dividing by a positive number keeps the order of the scores. The favorite only wins less often.

</details>

<details>
<summary>Why is the largest score subtracted before the exponential?</summary>

It changes nothing in the result, since the factor cancels, and it keeps every exponent at 0 or below. Without it, large scores or low temperatures give infinity divided by infinity.

</details>
