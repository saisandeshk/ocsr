---
name: math-cross-entropy
title: The forecaster who was always sure
tags: [math, information-theory, loss]
difficulty: Beginner
---

## Statement

Two people forecast the weather. The first one says "70% rain" on many days, and it rains on 70% of them. The second one always says 100% or 0%, and is right nine times out of ten. Who is better? One needs a price for each forecast. Take the *surprise* at what really came, $-\log(\text{probability given to it})$. Who gave 100% to the sun and gets rain pays an infinite price.

If the true probabilities are $p$ and somebody believes in $q$, the average price is the *cross-entropy*

$$H(p, q) = -\sum_i p_i \log_b q_i$$

Write two functions.

`cross_entropy(p, q, base=2.0)` returns it as a `float`. `p` and `q` are $(K,)$.

`mean_price(rain, forecast)` is about real days: `rain` is $(N,)$ with `True` for days with rain, and `forecast` is $(N,)$ with the probabilities given to rain. Return the mean surprise in bits, as a `float`.

### Example

If it rains on 70% of the days, it is cheapest to say so. More caution costs, and more boldness costs more. Then ten days with an honest forecast, and ten with one that was too sure once.

```python
p = np.array([0.7, 0.3])
for q in (0.5, 0.7, 0.99):
    print(q, round(cross_entropy(p, np.array([q, 1 - q])), 3))
rain = np.array([1, 1, 0, 1, 1, 0, 1, 1, 0, 1], bool)
print(round(mean_price(rain, np.full(10, 0.7)), 3))
sure = np.array([1, 1, 0, 1, 1, 0, 1, 1, 0, 0.0])
print(mean_price(rain, sure))
```

```text output
0.5 1.0
0.7 0.881
0.99 2.003
0.881
inf
```

### Rules

- A case that never happens, $p_i = 0$, costs nothing, whatever $q_i$ is.
- A case that can happen and was given the probability 0 makes the result `inf`.
- There is no warning in either case, and no `nan`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which cases count</summary>

Which of the probabilities decides if a term is part of the sum at all? Look only at those terms.

</details>

<details>
<summary>Hint 2: the day of a forecast</summary>

On a rainy day, the price depends on the number that was given. On which number does it depend on a dry day?

</details>

## Theory

### Why honesty is the best policy

Let $p$ be fixed. Which $q$ makes the price smallest? Compare with $q = p$:

$$H(p, q) - H(p, p) = \sum_i p_i \ln \frac{p_i}{q_i} \ge \sum_i p_i \Big( 1 - \frac{q_i}{p_i} \Big) = 1 - \sum_i q_i \ge 0$$

This uses $\ln x \ge 1 - 1/x$. So nobody can do better than to say what they believe. If one were paid by "right or wrong" instead, one would have to round 70% up to 100%.

At $q = p$, a price remains: $H(p, p)$, the [entropy](math-entropy). It is the part that nobody can avoid, as the weather is uncertain in itself. The difference has a name of its own, the [Kullback-Leibler divergence](math-kl-divergence).

### From days to the formula

Let the same forecast $q$ be given on many days. The surprise $-\log q_i$ comes up on a share $p_i$ of them. So the mean over the days goes to $\sum_i p_i \cdot (-\log q_i)$, the cross-entropy. That is why the mean surprise on data is called cross-entropy too.

## Explanation

The two arguments have different parts: $p$ says how often, $q$ says how expensive. Exchanged, the formula gives another number.

A classifier is trained with this price. For each example, $p$ is 1 for the right class and 0 for all others, so only $-\log q$ of the right class is left. In code one computes it [from the scores before the softmax](dl-core-cross-entropy-loss), since a probability that was rounded to 0 would make the loss infinite.

Many programs put a small number such as `1e-12` in place of 0. Then the forecaster who was wrong and quite sure pays 40 bits instead of an infinite amount. It is a useful habit for training, and it hides that such a forecast is absurd. A real forecaster never says 0% or 100% about something that can go either way.

## Afterwards

<details>
<summary>What do $p$ and $q$ mean in the cross-entropy $-\sum p_i \log q_i$?</summary>

$p$ is what really happens, and $q$ what somebody believes. The sum is the average surprise.

</details>

<details>
<summary>For which $q$ is the cross-entropy smallest, and how large is it then?</summary>

For $q = p$. Then it is the entropy of $p$.

</details>

<details>
<summary>Somebody gives 0% to an event that happens. What does it cost?</summary>

An infinite amount. The logarithm of 0 has no limit.

</details>
