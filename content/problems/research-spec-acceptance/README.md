---
name: research-spec-acceptance
title: 'Speculative decoding: keep the guess?'
tags: [language-models, inference, sampling, papers]
difficulty: Beginner
---

## Statement

A large model writes slowly, because it runs once for every token. *Speculative decoding* puts a small, fast model in front of it. The small one writes a few tokens ahead, the draft, and the large one looks at all of them in a single run. Then it decides for each token, in order, whether it stays.

The text has to be as if the large model had written it alone. For this the decision is left to chance. Let the draft have drawn a token that has the probability $q$ in the small model and $p$ in the large one. The token is kept with the probability

$$\min\!\left(1, \frac{p}{q}\right)$$

Write `acceptance_prob(p, q)`, which returns this number. `p` and `q` are either two numbers, or two arrays of the same shape $(K,)$ with one entry for each of $K$ drafted tokens, and then so is the result.

### Example

The large model likes the first token twice as much as the small one did, so it stays for sure. The second it likes only half as much.

```python
print(acceptance_prob(0.6, 0.3), acceptance_prob(0.2, 0.4))
print(acceptance_prob(np.array([0.6, 0.2, 0.09]), np.array([0.3, 0.4, 0.9])))
```

```text output
1.0 0.5
[1.  0.5 0.1]
```

### Rules

- `q` is above 0, because the small model has drawn the token. `p` can be 0, and then the token never stays.
- For two numbers the result is a `float`, not an array.

### Hints

<details>
<summary>Hint 1: the smaller of two</summary>

Python's `min` compares two numbers. With an array it stops, since `array < 1` has more than one answer. NumPy has a function that takes the smaller one at each place.

</details>

<details>
<summary>Hint 2: a number back for a number</summary>

NumPy's functions return their own kind of number. `np.ndim(x)` is 0 for a plain number, and `float(...)` turns the result into one.

</details>

## Theory

### Why this keeps the text the same

Say there are only two tokens, `a` and `b`. The small model gives them 0.6 and 0.4, the large one 0.3 and 0.7.

- `a` is drawn with 0.6 and kept with $0.3 / 0.6 = 0.5$. So it is written with $0.6 \cdot 0.5 = 0.3$, exactly as often as the large model wants it.
- `b` is drawn with 0.4 and always kept, which gives 0.4. The large model wants 0.7, so 0.3 are missing.
- In $0.6 \cdot 0.5 = 0.3$ of all cases an `a` was thrown away. If `b` is written every time then, it has its 0.7.

In general, a token is drawn and kept with the probability $q \cdot \min(1, p/q) = \min(q, p)$, never more than $p$. What is missing is filled in after a token was thrown away. How, is the [next problem](research-spec-residual).

### How often a draft survives

Added up over all tokens, a drafted one is kept with the probability $\sum_x \min(p(x), q(x))$. This is the overlap of the two distributions: 1 if they are equal, 0 if they have no token in common. The better the small model imitates the large one, the more of its work is used.

## Explanation

`np.minimum(1.0, p / q)` works for one token and for a whole draft. `np.min` looks similar and is something else: it returns the smallest value of an array.

A tempting rule would be to keep a token when the large model finds it the most likely one, or when $p > q$. Both change the text. With the first, only the favorites survive, and the output has the variety of temperature 0. The random decision is what makes the result exact.

## Afterwards

<details>
<summary>With which probability is a drafted token kept?</summary>

$\min(1, p/q)$: always when the large model likes it at least as much as the small one did, otherwise in proportion.

</details>

<details>
<summary>Speculative decoding changes the speed. What does it change in the text?</summary>

Nothing. Each token comes out with the probability that the large model gives it.

</details>

<details>
<summary>What makes a small model a good one for drafting?</summary>

It is much faster, and its probabilities overlap with those of the large one. The overlap, $\sum_x \min(p(x), q(x))$, is the share of its tokens that is kept.

</details>
