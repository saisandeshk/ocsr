---
name: problem-133-softmax-temperature
title: Leave me ten words to choose from
tags: [softmax, entropy, language-models]
difficulty: Intermediate
---

## Statement

A language model gives a score to each word. A *temperature* $T$ decides how these become probabilities:

$$p_i = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}$$

A small $T$ makes the best word nearly certain, a large one makes all words alike. But what does $T = 0.7$ mean? After one text it leaves two words worth considering, after another one two hundred. Often one wants it the other way round: "be as undecided as among ten equal words", and the temperature should follow.

How undecided a distribution is, is told by its [entropy](math-entropy). It is worth

$$e^{H}, \qquad H = -\sum_i p_i \ln p_i$$

equally likely choices.

Write two functions. `logits` is $(V,)$, the scores $z$.

`softmax(logits, temperature)` returns the probabilities, $(V,)$.

`temperature_for(logits, choices)` returns the temperature at which the distribution is worth this many choices, as a `float`.

### Example

The scores of six words. At $T = 1$ they are worth about three choices. For exactly two, it has to be colder, and for five much warmer.

```python
z = np.array([5.0, 4.5, 3.0, 2.0, 1.0, -2.0])
p = softmax(z, 1.0)
print(p.round(3), round(float(np.exp(-np.sum(p * np.log(p)))), 2))
for choices in (2, 5):
    T = temperature_for(z, choices)
    print(choices, round(T, 3), softmax(z, T).round(3))
```

```text output
[0.552 0.335 0.075 0.027 0.01  0.001] 2.82
2 0.539 [0.702 0.278 0.017 0.003 0.    0.   ]
5 3.199 [0.314 0.269 0.168 0.123 0.09  0.035]
```

### Rules

- `softmax` works for scores of any size and for temperatures from $10^{-6}$ to $10^6$, without a warning, `inf` or `nan`.
- `choices` lies between 1 and $V$, at least 0.01 away from both. The best score occurs only once, and the answer lies between $10^{-4}$ and $10^4$.
- At the temperature that you return, the number of choices is right up to a relative error of `1e-6`.
- `logits` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: large scores</summary>

All probabilities stay the same if you add a number to all scores. Which number makes the largest exponent 0?

</details>

<details>
<summary>Hint 2: searching</summary>

If $T$ grows, does the number of choices grow or shrink? You know two temperatures between which the answer lies. How do you halve an interval that reaches from $10^{-4}$ to $10^4$?

</details>

## Theory

### Why the search always works

Write $\beta = 1/T$. With $Z = \sum_j e^{\beta z_j}$, the probabilities are $p_i = e^{\beta z_i} / Z$, and

$$H = -\sum_i p_i (\beta z_i - \ln Z) = \ln Z - \beta\, E[z]$$

$E[z]$ is the mean score. The derivative of $\ln Z$ by $\beta$ is $E[z]$, and that of $E[z]$ is the variance of the scores. So

$$\frac{dH}{d\beta} = E[z] - E[z] - \beta\, \text{Var}(z) = -\beta\, \text{Var}(z)$$

This is negative as long as the scores differ. Entropy falls with $\beta$, and so rises with $T$, without a single dip. From $T \to 0$, where one word is certain, to $T \to \infty$, where all are equal, it passes every value between 1 and $V$ choices exactly once.

## Explanation

The interval is halved by its geometric mean, $\sqrt{\text{low} \cdot \text{high}}$, since temperatures differ by factors. In this way, one comes from $10^{-4}$ and $10^4$ to 10 digits in about 40 steps.

[Sampling words](problem-192-temperature-sampling) uses a fixed temperature, and the number of choices then changes from word to word. That is mostly what one wants: after "Once upon a" there should be little choice. A fixed number of choices is what *t-SNE* needs, a method that draws maps of data. There each point gets a temperature of its own, so that it has, say, 30 neighbors, in dense regions as in empty ones. The parameter is called perplexity.

Without subtracting the largest score, a score of 1000 at $T = 1$ gives $e^{1000}$, which overflows, and the probability becomes `nan`. After subtracting, all exponents are 0 or negative. What becomes 0 then really is as good as 0.

For $T \to 0$ the softmax picks the largest score. Taking $T = 0$ divides by zero, so programs treat it as a case of its own.

## Afterwards

<details>
<summary>What does a higher temperature do to the probabilities of a softmax?</summary>

It makes them more alike. Their entropy grows.

</details>

<details>
<summary>Why does one subtract the largest score before the softmax?</summary>

The result stays the same, and no exponential can overflow.

</details>

<details>
<summary>How do you find the temperature for a given number of choices?</summary>

By halving an interval: the entropy only rises with the temperature.

</details>
