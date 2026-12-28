---
name: problem-155-stable-logsumexp
title: Who wrote this page?
tags: [numerics, probability, log-space]
difficulty: Intermediate
---

## Statement

A page has 400 words. A model of an author gives each word a probability, say 0.001. The probability of the whole page is the product, $10^{-1200}$, and no computer can hold that: below $5 \cdot 10^{-324}$ there is only 0. So one adds logarithms instead of multiplying.

But then who wrote the page, if there are three candidates? That takes a *sum* of probabilities, and all that we have is their logarithms. One needs

$$\log \sum_i e^{a_i}$$

without ever computing an $e^{a_i}$.

Write two functions.

`log_sum(logs)` takes the logarithms of some numbers, $(N,)$, and returns the logarithm of their sum, as a `float`.

`authors(log_words)` takes the logarithm of the probability of each word under each author, $(A, W)$. The words count as independent, and before reading, all authors are equally likely. Return the probability that each one wrote the page, $(A,)$.

### Example

First, numbers that can be checked. Then a sum of two numbers that do not exist for a computer. At last a page of 400 words, and three authors who use them a little differently.

```python
print(round(log_sum(np.log([0.1, 0.2, 0.3])), 4), round(np.log(0.6), 4))
print(log_sum(np.array([-1200.0, -1200.0])))
rng = np.random.default_rng(1)
log_words = np.log(rng.uniform(0.0008, 0.0012, size=(3, 400)))
pages = log_words.sum(axis=1)
print(pages.round(1), np.exp(pages))
print(authors(log_words).round(3))
```

```text output
-0.5108 -0.5108
-1199.30685281944
[-2767.9 -2762.8 -2762.6] [0. 0. 0.]
[0.003 0.453 0.544]
```

### Rules

- The numbers in `logs` may be of any size, positive or negative. The result has no overflow, and there is no warning.
- An entry may be `-inf`, the logarithm of 0. If all of them are, `log_sum` returns `-inf`.
- For `authors`, at least one author can have written the page.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a common factor</summary>

$10^{-1200} + 10^{-1201}$ is $10^{-1200} \cdot (1 + 0.1)$. What is that in logarithms?

</details>

<details>
<summary>Hint 2: which factor</summary>

Pull out the largest number. How large are the others then, at most?

</details>

<details>
<summary>Hint 3: who it was</summary>

By Bayes' rule, the probability of an author is that of the page under this author, divided by the sum over all authors. How does one divide in logarithms?

</details>

## Theory

### Pull out the largest

Let $m = \max_i a_i$. Then

$$\log \sum_i e^{a_i} = \log \Big( e^m \sum_i e^{a_i - m} \Big) = m + \log \sum_i e^{a_i - m}$$

All exponents on the right are at most 0, and one of them is exactly 0. So the sum lies between 1 and $N$, and neither it nor its logarithm can go wrong. Terms that are rounded to 0 are smaller than the largest one by a factor of $10^{300}$, and nobody misses them.

### A maximum with soft edges

The same line gives

$$m \;\le\; \log \sum_i e^{a_i} \;\le\; m + \log N$$

So the function is close to the maximum, and unlike the maximum it is smooth everywhere. Its derivative by $a_i$ is $e^{a_i} / \sum_j e^{a_j}$. That is the *softmax*. It is precisely the probability of author $i$.

## Explanation

Every loss of a classifier contains this function. The cross-entropy with scores $z$ is $-z_{\text{right}} + \log \sum_j e^{z_j}$. That is why PyTorch wants the scores and not the probabilities in `cross_entropy`: it can then compute in logarithms all the way. Who takes the softmax first and the logarithm afterwards gets $\log 0$ for a very wrong answer.

SciPy has `logsumexp`, and NumPy has `np.logaddexp` for two numbers.

A difference of 7 in the logarithm is a factor of 1100. So a few hundred words, each of which says next to nothing, are together nearly certain. They are *too* certain, in fact: words are not independent, and who takes them so counts the same evidence several times. The order of the authors is mostly right, but the probabilities are too extreme.

If all entries are `-inf`, then $m - m$ is $-\infty + \infty$, which is `nan`. That case needs a line of its own.

## Afterwards

<details>
<summary>Why does one add logarithms of probabilities instead of multiplying the probabilities?</summary>

A product of some hundred probabilities is smaller than the smallest float and becomes 0.

</details>

<details>
<summary>How do you compute $\log \sum e^{a_i}$ without overflow?</summary>

Subtract the largest $a_i$ from all, compute it, and add the largest one again.

</details>

<details>
<summary>Between which bounds does $\log \sum e^{a_i}$ lie for $N$ numbers?</summary>

Between the maximum and the maximum plus $\log N$.

</details>
