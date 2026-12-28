---
name: research-scaling-fit-exponent
title: Four small runs predict a large one
tags: [scaling-laws, regression]
difficulty: Intermediate
---

## Statement

A run with ten billion weights costs a fortune. Before you pay for it, you would like to know which loss it will reach. Runs with a million, ten million and a hundred million weights are cheap, and the losses follow a simple law:

$$L(N) = c + a \cdot N^{-b}$$

The *floor* $c$ is what no model can get below, because text is not completely predictable. What lies above it shrinks by the same factor whenever $N$ grows ten times.

If $c$ is known, the rest is a straight line: $\ln(L - c) = \ln a - b \ln N$. So try several floors, and fit a line for each. Write

- `fit(N, loss, floors)`: for each $c$ in `floors` that lies below all losses, fit the line by least squares, that is, minimize the squared errors of $\ln(L - c)$. Return the `(a, b, c)` with the smallest *mean squared error of the loss itself*, $L(N)$ against `loss`, and the first of several equal ones.
- `predict(N, law)`: the loss by the law `(a, b, c)`.

### Example

Runs with one to a thousand million weights, and what they say about ten billion. The true law has $c = 1.7$. Whoever leaves the floor out is far too hopeful.

```python
N = np.array([1e6, 1e7, 1e8, 1e9])
loss = 1.7 + 60 * N**-0.25 + np.array([0.004, -0.003, 0.002, -0.001])
law = fit(N, loss, np.linspace(0, 1.8, 181))
print(np.round(law, 3))
print(round(predict(1e10, law), 3), round(1.7 + 60 * 1e10**-0.25, 3))
print(round(predict(1e10, fit(N, loss, np.zeros(1))), 3), "with a floor of 0")
```

```text output
[60.405  0.25   1.7  ]
1.889 1.89
1.628 with a floor of 0
```

### Rules

- `a`, `b` and `c` are floats. There are at least two different sizes.
- A floor that is equal to one of the losses or above it is skipped. At least one floor can be used.
- `N` and `loss` are not changed.

### Hints

<details>
<summary>Hint 1: a line for one floor</summary>

`np.polyfit(x, y, 1)` returns the slope and the value at 0 of the best line. What are `x` and `y` here, and how do you get `a` and `b` from the line?

</details>

<details>
<summary>Hint 2: comparing the floors</summary>

The errors of $\ln(L - c)$ cannot be compared for different $c$, since they are measured on different scales. Go back to the loss first.

</details>

## Theory

### A law that is a line on the right paper

$N^{-b}$ is a straight line if both axes are logarithmic: every step to the right by a factor of ten goes down by the same distance. That a loss follows such a law over five or six powers of ten was found in 2020, and nobody has a full explanation. It is what made people dare to build very large models.

### Why the floor decides

Close to the floor, the curve on logarithmic paper bends and flattens. If one leaves the floor out, the fit draws a straight line through a curve, and the line goes on falling forever. The further one looks ahead, the larger the mistake: at ten times the largest run, it is a small one, and at a thousand times the prediction is worthless.

From a few runs, floor and exponent cannot be told apart well: a higher floor with a steeper law looks nearly the same as a lower one with a flatter law. So trust such a prediction for the next factor of ten, perhaps two.

## Explanation

The loop over the floors is a search in one dimension, and inside of it is a calculation with an exact answer. That is much safer than a general optimizer for all three numbers at once.

All runs have to be trained well, each with its own best learning rate, and with enough data. A law through badly trained points predicts another badly trained point.

The same method works for the number of tokens in place of $N$, and with [both together](research-chinchilla-optimal-tokens) one finds out how to spend a given budget.

## Afterwards

<details>
<summary>What does the law of the loss look like, and why does one fit it with logarithms?</summary>

$L = c + a N^{-b}$. With the floor $c$ taken away, the logarithm of the rest is a straight line over the logarithm of the size.

</details>

<details>
<summary>What happens if one leaves out the floor?</summary>

The predictions for large models are too low. The line goes on falling, and the real loss flattens.

</details>
