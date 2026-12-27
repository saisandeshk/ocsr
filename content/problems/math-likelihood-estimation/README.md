---
name: math-likelihood-estimation
title: How long do customers stay, if most have not left yet?
tags: [math, statistics, likelihood]
difficulty: Intermediate
---

## Statement

A service opened 90 days ago. Three customers have left, after 10, 25 and 40 days. The other five are still there. How long does a customer stay on average? The mean of the three, 25 days, is far too small: it forgets all who stay long. Yet nobody knows when those will leave.

*Maximum likelihood* can use what one does know. Take a model with one unknown number, and choose this number so that what has happened becomes as likely as possible. Here, a customer leaves on any day with the same small rate $\lambda$, however long they have been there. Then

- the density of leaving at the time $t$ is $\lambda e^{-\lambda t}$,
- the probability of *still being there* at the time $t$ is $e^{-\lambda t}$.

Write two functions. `days` is $(N,)$: how long each customer has been there. `left` is $(N,)$: `True` if they left at that time, `False` if they are still there.

`log_likelihood(rate, days, left)` returns the logarithm of the product of all these numbers, as a `float`.

`best_rate(days, left)` returns the rate for which this is largest, as a `float`.

### Example

The rate is 3 in 495 customer days. So a customer stays for 165 days on average. A rate of 1/25, from the mean of those who left, explains the data far worse.

```python
days = np.array([10, 25, 40, 60, 90, 90, 90, 90])
left = np.array([True, True, True, False, False, False, False, False])
rate = best_rate(days, left)
print(round(rate, 5), round(1 / rate, 1))
for r in (rate, 1 / 25, 1 / 1000):
    print(round(log_likelihood(r, days, left), 2))
```

```text output
0.00606 165.0
-18.32
-29.46
-21.22
```

### Rules

- `rate` is above 0, and at least one of the `days` is.
- If nobody has left, the best rate is 0.
- It has to work for a million customers. A product of a million small numbers is rounded to 0.
- Do not search for the best rate. There is a formula, which you find with paper and pencil.

### Hints

<details>
<summary>Hint 1: two kinds of customers</summary>

Which factor does somebody contribute who has left, and which one somebody who has not? What is the logarithm of each?

</details>

<details>
<summary>Hint 2: the best rate</summary>

In the sum of all logarithms, $\ln \lambda$ occurs once for some customers, and $-\lambda t$ for all of them. Differentiate with respect to $\lambda$, and set it to zero.

</details>

## Theory

### The rate is events per time

Let $k$ customers have left, and let $T$ be the sum of all days, of those who left and those who did not. Then

$$\ell(\lambda) = \sum_{\text{left}} (\ln \lambda - \lambda t_i) + \sum_{\text{still there}} (-\lambda t_i) = k \ln \lambda - \lambda T$$

$$\ell'(\lambda) = \frac{k}{\lambda} - T = 0 \quad\Longrightarrow\quad \lambda = \frac{k}{T}$$

The second derivative $-k / \lambda^2$ is negative, so this is a maximum. The formula is what one would say in plain words: departures divided by the time in which somebody could have departed. The mean stay is $1/\lambda = T / k$.

### Why the logarithm

The logarithm grows with its argument, so the product and its logarithm are largest for the same $\lambda$. It turns the product into a sum, which one can differentiate term by term, and which no computer rounds to zero.

## Explanation

Data of this kind are called *censored*: one knows only that the true value is larger than the one seen. They are common: machines that still run, patients who are still alive when a study ends, a video that is still being watched. Throwing out the unfinished cases makes the answer too small. Counting them as if they had ended does so too.

A likelihood is no probability of the parameter. $\ell(\lambda)$ says how well $\lambda$ explains the data. How probable $\lambda$ is depends also on what one knew before, as in [the next problems](problem-21-map-bernoulli-estimate).

With the negative logarithm of the likelihood as a loss, training a network is the same method. The model gives a probability to each observed answer, and its weights are changed until the answers are as likely as possible. There is no formula for the maximum then, so one goes [downhill](math-gradient-descent).

The assumption that the rate does not depend on the time is strong. Many customers leave in the first week. One can see it by estimating the rate for each week on its own, with the same formula.

## Afterwards

<details>
<summary>What does maximum likelihood choose?</summary>

The parameters of the model under which the observed data are most likely.

</details>

<details>
<summary>Why does one maximize the logarithm of the likelihood?</summary>

It has its maximum at the same place, turns the product into a sum, and is not rounded to 0 for many data.

</details>

<details>
<summary>Some machines of a test still run. Can you leave them out when you estimate the lifetime?</summary>

No, the estimate would be too small. Each one that still runs contributes the probability of having lasted so long.

</details>
