---
name: research-dropout-expectation
title: The mean stays, and noise comes along
tags: [regularization, attention, probability]
difficulty: Intermediate
---

## Statement

*Dropout* turns off numbers at random while a network is trained, each with the probability $p$. What is left is divided by $1 - p$, so that the sum stays the same on average, and after the training nothing has to be changed. In attention, it is used on the *weights*: now and then a word is not allowed to look at another one, and so it learns not to rely on a single one.

The average stays the same. A single draw does not. How much noise does dropout bring along?

- `dropout(x, p, rng)` turns off the entries of an array of any shape. Draw one number for each with `rng.random(x.shape)`. An entry whose number is below $p$ becomes 0, and all others are divided by $1 - p$.
- `noise(weights, values, p)` is for one word in attention. It gets $y = \sum_s w_s v_s$, from weights $(T,)$ that add up to 1 and values $(T, d)$. With dropout on the weights, $y$ is different in each step of the training. Return the standard deviation of each of its $d$ numbers, $(d,)$, computed exactly and not by trying it out.

### Example

A word that looks evenly at 64 others, and one that looks at a single one. In 20,000 draws, the mean is what it is without dropout, and the spread is the one from `noise`. Relying on one word is much noisier.

```python
rng = np.random.default_rng(0)
values = np.ones((64, 1))
for weights in (np.full(64, 1 / 64), np.eye(64)[0]):
    draws = [dropout(weights, 0.1, rng) @ values for _ in range(20_000)]
    print(f"mean {np.mean(draws):.3f}  spread {np.std(draws):.3f}", end="  ")
    print(f"exact {noise(weights, values, 0.1)[0]:.3f}")
```

```text output
mean 1.000  spread 0.041  exact 0.042
mean 1.002  spread 0.331  exact 0.333
```

### Rules

- $p$ is at least 0 and below 1. With $p = 0$, nothing changes.
- `x` is not changed, and the result is an array of floats of the same shape.

### Hints

<details>
<summary>Hint 1: one random factor for each weight</summary>

Each weight is multiplied by a random number that is either 0 or $\frac{1}{1-p}$. What are the mean and the variance of this number?

</details>

<details>
<summary>Hint 2: a sum of independent parts</summary>

The variance of a sum of independent numbers is the sum of their variances. And a fixed factor $c$ in front of a random number multiplies its variance by $c^2$. What is the fixed factor here?

</details>

## Theory

### The mean and the variance of the factor

The factor $m$ is $\frac{1}{1 - p}$ with the probability $1 - p$, and 0 otherwise. So

$$E[m] = (1 - p) \cdot \frac{1}{1 - p} = 1 \qquad\qquad \operatorname{Var}[m] = \frac{1 - p}{(1 - p)^2} - 1 = \frac{p}{1 - p}$$

The first says why nothing has to be corrected later. The second is the price: 0.11 for $p = 0.1$, and 1 for $p = 0.5$.

### The noise of the sum

Each part $w_s v_s$ is multiplied by a factor of its own. The variances add up:

$$\operatorname{Var}[y] = \frac{p}{1 - p} \sum_s w_s^2\, v_s^2$$

If the weight is spread over $T$ words, $\sum w_s^2$ is about $\frac1T$, and the noise nearly disappears. If it is all on one word, it is 1. So dropout punishes a word for relying on a single other one, and leaves alone the one that asks many. That is exactly the effect one wants.

## Explanation

After dropout, the weights of a row no longer add up to 1. That is right. Dividing by their new sum would take the noise out again, and the word would hardly notice that somebody is missing.

When the model is used, dropout is off. Forgetting this is one of the most frequent mistakes: `model.eval()` in PyTorch turns it off, and a model without this line gives another answer every time it is asked.

Models that are trained on more text than they could ever learn by heart do not use dropout at all. It works against memorizing, and they see most texts only once. When such a model is tuned with a few thousand examples, it is useful again.

## Afterwards

<details>
<summary>Why is what is left after dropout divided by 1 - p?</summary>

So that the sum stays the same on average. Then nothing has to be changed when dropout is turned off after the training.

</details>

<details>
<summary>For which words does dropout on the attention weights cause the most noise?</summary>

For those that put all their weight on one other word. With the weight spread over many, the noise nearly cancels.

</details>
