---
name: problem-163-length-normalized-beam-search
title: A fair score for long texts
tags: [language-models, decoding, beam-search]
difficulty: Beginner
---

## Statement

*Beam search* follows several beginnings of a text at once, its beams, and at the end it has a handful of finished texts. Each comes with a score: the sum of the log-probabilities of its tokens. Now it has to pick one, and the plain sum is not fair. Every token has a probability below 1, so its logarithm is negative, and each further token makes the sum smaller. The shortest text wins, whether it is good or not.

The remedy is to divide the score by the length, raised to a power $\alpha$ between 0 and 1:

$$\text{fair score} = \frac{\text{score}}{\text{length}^{\alpha}}$$

Write `solve(beams, alpha)`. `beams` is a list of pairs `(tokens, score)`. Return the pair with the largest fair score.

### Example

Three finished texts with one, three and five tokens. The larger $\alpha$ is, the longer the one that wins.

```python
beams = [([7], -1.2), ([5, 2, 9], -2.1), ([5, 2, 8, 1, 4], -2.9)]
for alpha in (0.0, 0.6, 1.0):
    print(alpha, solve(beams, alpha))
```

```text output
0.0 ([7], -1.2)
0.6 ([5, 2, 9], -2.1)
1.0 ([5, 2, 8, 1, 4], -2.9)
```

### Rules

- Return the pair as it is in the list, with its old score.
- A text without tokens counts as if it had the length 1.
- If two fair scores are equal, the pair whose list of tokens is smaller wins, in the order in which Python compares lists: `[1, 2] < [1, 3]`, and `[1] < [1, 2]`.
- With an empty list of beams or an `alpha` below 0, raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: a key for each pair</summary>

`max(beams, key=...)` and `min(beams, key=...)` compare the pairs by what the key says. What is the key, if only the fair score counts?

</details>

<details>
<summary>Hint 2: two wishes in one key</summary>

A key can be a tuple. Its second part decides when the first parts are equal. You want a *large* score and a *small* list of tokens. You cannot turn a list around, but you can turn a number around.

</details>

## Theory

### What the division means

A text with $n$ tokens of the probabilities $p_1, \dots, p_n$ has the score $\ln p_1 + \dots + \ln p_n$. Divided by $n$, with $\alpha = 1$, this is the mean of the logarithms, which is the logarithm of the *geometric mean* of the probabilities: how sure the model is of a token, on average.

Ten tokens of 0.8 each give $10 \cdot \ln 0.8 = -2.23$, and two tokens of 0.5 each give $2 \cdot \ln 0.5 = -1.39$. The plain sum prefers the second text, although the model was much less sure of each of its tokens. Per token it is $-0.22$ against $-0.69$, and the first one wins.

### Why not always the full mean

With $\alpha = 1$, a text can win by adding tokens that are almost certain, such as the rest of a stock phrase, since they pull the mean up. An $\alpha$ between the two ends is a compromise. It is chosen by trying, on texts whose good answers are known.

## Explanation

`min` with the key `(-fair, tokens)` has both wishes in one comparison: the smallest $-\text{fair}$ is the largest fair score, and among equal ones the smaller list wins. With `max` one would have to turn the list around, by negating every token for example. This goes wrong when one list is the beginning of the other, because the longer one is always the larger.

The system for translation that Google described in 2016 used $\left(\frac{5 + \text{length}}{6}\right)^{\alpha}$ in place of $\text{length}^\alpha$, with $\alpha$ between 0.6 and 0.7. The added 5 makes the rule gentler for very short texts. In the Hugging Face library the power is called `length_penalty`, a name that misleads: a larger value favors longer texts.

## Afterwards

<details>
<summary>Why does beam search favor short texts if the scores are plain sums?</summary>

Every token adds the logarithm of a probability, which is negative. So each further token lowers the score, no matter how good it is.

</details>

<details>
<summary>What is the score divided by the length?</summary>

The mean log-probability of a token, which is the logarithm of the geometric mean of the probabilities. It says how sure the model is of a token, whatever the length.

</details>
