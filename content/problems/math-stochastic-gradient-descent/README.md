---
name: math-stochastic-gradient-descent
title: Look at each example once, then forget it
tags: [math, optimization, sgd]
difficulty: Intermediate
---

## Statement

A sensor sends a new pair of numbers every second, for years. You cannot store them, and you cannot compute the gradient over all data, since "all data" never exist. *Stochastic gradient descent* does not need them. It takes the slope from a single example, takes a small step, and forgets the example.

For a linear model and the error $\frac{1}{2}(x_n \cdot w - y_n)^2$ of example $n$, the step is

$$w \leftarrow w - \eta_n\, (x_n \cdot w - y_n)\, x_n$$

The learning rate $\eta_n$ may depend on $n$, and a lot depends on this. With a constant rate, $w$ never comes to rest: every new example pulls it to and fro. With a falling rate, the noise averages out.

Write two functions.

`one_by_one(X, y, rate)` starts at $w = 0$ and goes once through the rows of `X`, $(N, D)$, with the answers `y`, $(N,)$, in their order. `rate` is a function: `rate(n)` is $\eta_n$, with $n = 1$ for the first example. Return the weights after each example, $(N, D)$.

`mean_so_far(values)` returns the mean of the first $n$ values for each $n$, $(N,)$, by calling the first function. The mean is a special case of it.

### Example

Noisy points on the line $1 + 2t$. After 20,000 examples, the weights still tremble with a constant rate. With a falling one, they have come to rest next to 1 and 2.

```python
rng = np.random.default_rng(0)
t = rng.uniform(-1, 1, size=20_000)
X, y = np.column_stack([np.ones_like(t), t]), 1 + 2 * t + rng.normal(size=20_000)
for rate in (lambda n: 0.1, lambda n: 3 / (n + 30)):
    W = one_by_one(X, y, rate)
    print(W[-1].round(3), np.abs(W[-1000:] - [1, 2]).mean().round(3))
print(mean_so_far(np.array([4.0, 6.0, 2.0])))
```

```text output
[0.662 1.697] 0.192
[1.    1.995] 0.002
[4. 5. 4.]
```

### Rules

- The rows are taken in the order in which they come, without shuffling.
- For $n$ values, the last entry of `mean_so_far` is exact up to rounding.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a mean as a model</summary>

A model with a single weight and the input 1 predicts $w$ for everybody. Which $w$ has the smallest squared error? What is `X` then?

</details>

<details>
<summary>Hint 2: which rate gives the mean?</summary>

After $n - 1$ values, $w$ is their mean. Write the mean of $n$ values as $w - \eta\,(w - y_n)$. What is $\eta$?

</details>

## Theory

### The mean, step by step

Let $m_{n-1}$ be the mean of the first $n - 1$ values. Then

$$m_n = \frac{(n-1)\, m_{n-1} + y_n}{n} = m_{n-1} - \frac{1}{n}\, (m_{n-1} - y_n)$$

This is the step from above with $x = 1$ and $\eta_n = \frac{1}{n}$. So everybody who has kept a running mean has done stochastic gradient descent.

With a constant rate $\eta$ instead, it becomes $m \leftarrow (1 - \eta)\, m + \eta\, y$. Older values fade away by the factor $1 - \eta$ per step. This is the *exponential moving average*, which remembers about the last $1 / \eta$ values.

### Why a random slope is good enough

If example $n$ is drawn at random, the expectation of its gradient is the gradient over all examples. So each step points in the right direction *on average*. The errors of the steps are independent. With small steps they average out, and with large ones they do not have the time to.

## Explanation

The two rates answer two needs. A falling rate such as $c / n$ gets ever closer to the best weights, if the world stays as it is. A constant one forgets, and so can follow a world that changes. For a sensor that ages, the constant rate is the better one.

The rate must not fall too fast. With $1 / n^2$, all steps together have a finite length, and the weights may stop halfway. The classical conditions say that the sum of all rates must be infinite, and the sum of their squares finite.

In deep learning, one goes several times through a fixed set of data, shuffled anew each time. The rate is high for most of the training and [goes to zero at the end](dl-training-lr-warmup-cosine-decay), for the reason in the example: the trembling stops. And instead of one example, one takes [a batch](math-mini-batch-gradient-descent), since a GPU computes many of them in the time of one.

## Afterwards

<details>
<summary>What is stochastic about stochastic gradient descent?</summary>

The gradient comes from one randomly drawn example, or a few of them, and not from all data.

</details>

<details>
<summary>How do you keep a running mean without storing the values?</summary>

$m \leftarrow m - \frac{1}{n}(m - y_n)$. It is gradient descent with the rate $1/n$.

</details>

<details>
<summary>Why does one lower the learning rate at the end of training?</summary>

With a constant rate, each new example keeps pulling the weights around. With a falling one, they come to rest.

</details>
