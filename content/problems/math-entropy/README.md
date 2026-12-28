---
name: math-entropy
title: How many choices is this really?
tags: [math, information-theory]
difficulty: Beginner
---

## Statement

A language model has 50,000 words to choose from. After "Once upon a", it does not hesitate between 50,000: nearly all of the probability is on "time". How many choices are there *really*? Entropy gives the answer. It is the average *surprise*, where an event with the probability $p$ surprises by $-\log p$: not at all if it is certain, and very much if it is rare.

$$H = -\sum_i p_i \log_b p_i$$

With $b = 2$ it is counted in *bits*. $N$ equally likely choices have the entropy $\log_b N$. So the other way round, a distribution with the entropy $H$ is as uncertain as

$$b^H$$

equally likely choices. For language models, this number is called *perplexity*.

Write two functions. `probs` is $(K,)$ and adds up to 1.

`entropy(probs, base=2.0)` returns $H$, as a `float`.

`choices(probs)` returns the number of equally likely choices with the same entropy, as a `float`.

### Example

Eight equal cases. Then eight cases of which one is likely: that is worth about two choices. And a certain one.

```python
print(entropy(np.full(8, 1 / 8)), choices(np.full(8, 1 / 8)))
sure = np.array([0.86, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02])
print(round(entropy(sure), 3), round(choices(sure), 3))
print(entropy(np.array([0.0, 1.0])), choices(np.array([0.0, 1.0])))
```

```text output
3.0 8.0
0.977 1.969
0.0 1.0
```

### Rules

- A case with the probability 0 contributes 0. There is no warning and no `nan`.
- The result is never negative, not even $-10^{-16}$ or `-0.0`.
- `base` is any number above 1, such as `np.e` for *nats*.
- `probs` is not changed.

### Hints

<details>
<summary>Hint 1: zero times infinity</summary>

$0 \cdot \log 0$ has no value on paper. For $p \to 0$, though, $p \log p \to 0$. Which entries of `probs` do you hand to the logarithm?

</details>

<details>
<summary>Hint 2: another base</summary>

$\log_b x = \ln x / \ln b$.

</details>

## Theory

### Why the surprise is a logarithm

Two things should hold for a measure $s(p)$ of surprise. Rarer events surprise more. And for two independent events, the surprises add up: rain today *and* a six on the die is as surprising as both together. Their probability is the product, so

$$s(p \cdot q) = s(p) + s(q)$$

The functions that turn products into sums are the logarithms, and the minus makes the result positive. The base only sets the unit. With base 2, the unit is the surprise of a fair coin.

### Between one choice and K

$H$ is 0 only if one case is certain. It is largest for equal probabilities. To see the second, look at the surprise $-\ln p$ and compare with $K$ equal cases:

$$\ln K - H = \sum_i p_i \ln (K p_i) \ge \sum_i p_i \Big( 1 - \frac{1}{K p_i} \Big) \ge 1 - 1 = 0$$

This uses $\ln x \ge 1 - 1/x$. So $b^H$ always lies between 1 and $K$.

## Explanation

Entropy depends only on the probabilities, not on what they belong to. Whether the dice show 1 to 6 or 1000 to 6000 makes no difference. That is what separates it from the variance.

Adding a small number such as `1e-12` inside of the logarithm also avoids `nan`, and changes the result a little. Leaving out the zeros is exact.

A yes-or-no question gives at most one bit, so entropy is also [the least number of questions](problem-22-entropy-of-a-distribution) that one needs on average, and the least number of bits to store one draw.

A language model with a perplexity of 20 on a text is as unsure at each word, on average, as if it had to choose among 20 equal ones. [How it differs from what really comes](math-cross-entropy) is another question: a model can be very sure and wrong.

PyTorch and most papers use the natural logarithm. 1 nat is 1.443 bits. For $b^H$ the base plays no part.

## Afterwards

<details>
<summary>What is the entropy of a distribution, in words?</summary>

The average surprise, where a case with the probability $p$ surprises by $-\log p$.

</details>

<details>
<summary>Which distribution over $K$ cases has the largest entropy, and which the smallest?</summary>

Equal probabilities have the largest, $\log K$. A certain case has the entropy 0.

</details>

<details>
<summary>A language model has a perplexity of 20. What does this mean?</summary>

It is as unsure about the next word as if it chose among 20 equally likely ones.

</details>
