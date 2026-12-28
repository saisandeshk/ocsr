---
name: dl-training-universal-approximation
title: Bends at random places are enough, for one input (universal approximation)
tags: [deep-learning, theory, approximation]
difficulty: Intermediate
---

## Statement

A network with one hidden layer can come as close as one likes to any continuous function. This famous theorem sounds as if nothing were left to do. It is silent about one thing: how many units it takes.

You will measure it, with a network that needs hardly any training. The hidden layer is thrown together at random and never changed. Only the last layer is fitted, and since the output is linear in its weights, least squares finds the best ones at once.

- `hidden(X, W, b)` returns what the last layer sees, $(N, H + 1)$: the values $\max(0,\, x \cdot w_h + b_h)$ of the $H$ units, and a last column of ones. `X` is $(N, D)$, `W` is $(H, D)$ and `b` is $(H,)$.
- `fit(X, y, H, rng)` makes such a network for the values `y`, $(N,)$. It draws `rng.normal(size=(H, D))` and divides each row by its length, which gives `W`. Then it draws `rng.uniform(-1, 1, size=H)` and multiplies by $\sqrt D$, which gives `b`. The weights `c` of the last layer, $(H + 1,)$, make the sum of the squared errors on `X` as small as possible. Return `(W, b, c)`.
- `predict(X, network)` returns the outputs of such a triple, $(N,)$.

### Example

The function is a ripple around the origin, $\sin(4 \lVert x \rVert)$. The table shows which part of its variance is missed on new points, for more and more units, and for inputs with 1, 2, 4 and 8 numbers.

```python
units = (5, 20, 80, 320)
print("inputs", *(f"{H:7}" for H in units))
for D in (1, 2, 4, 8):
    rng, missed = np.random.default_rng(0), []
    X = rng.uniform(-1, 1, size=(6000, D))
    y = np.sin(4 * np.linalg.norm(X, axis=1))
    for H in units:
        network = fit(X[:3000], y[:3000], H, np.random.default_rng(1))
        error = predict(X[3000:], network) - y[3000:]
        missed.append(np.mean(error**2) / y[3000:].var())
    print(f"{D:6}", *(f"{m:7.2%}" for m in missed))
```

```text output
inputs       5      20      80     320
     1  19.60%   0.56%   0.00%   0.00%
     2  25.71%  20.91%   1.00%   0.10%
     4  98.83%  92.05%  48.85%  10.60%
     8  99.31%  76.36%  56.68%  26.57%
```

### Rules

- The two draws are made in this order, `W` first, and nothing else is drawn.
- If there are several best solutions for `c`, take the one of `np.linalg.lstsq`.
- `X` and `y` stay as they are.

### Hints

<details>
<summary>Hint 1: why is no training needed?</summary>

The hidden values do not change. What is left is a sum of known columns with unknown weights, in other words a [linear regression](regularized-linear-models-normal-equation).

</details>

<details>
<summary>Hint 2: the last column</summary>

`np.column_stack` puts a column beside a matrix. It belongs to the bias of the last layer.

</details>

## Theory

### What the theorem says

For every continuous function on a box, and for every error $\varepsilon > 0$, there are a number $H$ and weights such that one hidden layer with $H$ units is off by less than $\varepsilon$ everywhere. For one input it can be shown with a pencil: every unit is [a bend](problem-118-two-layer-mlp-forward), and a curve can be drawn with many small bends. The places of the bends need not even be good ones. If there are enough at random places, some will lie well.

### What it does not say

With one input, 20 bends cover the line closely. In a box with $D$ sides, a grid with 20 points on each side has $20^D$ points, and for $D = 8$ these are 25 billion. A function that ripples everywhere needs units everywhere. This is the *curse of dimension*, and the table shows it: 320 units miss more with eight inputs than 20 units with two.

The theorem promises that some $H$ is enough. It does not say that a computer can hold it, that there are enough examples to find the weights, or that the training gets there.

## Explanation

Two things are different in a real network. Its hidden weights are trained, so its bends move to where the function has something to say. If the function depends only on a few directions of the input, training finds them, and random directions do not. And it has several layers, so [later ones build on what earlier ones found](dl-training-representation-learning).

Real data help too. Pictures have millions of numbers, but the pictures that occur fill only a tiny part of all possible ones.

As a method, a random layer with a fitted end is better than its reputation. It is known as *random features* or *extreme learning machine*, it takes one call of `lstsq`, and it is a good first check whether a problem is hard. With infinitely many units, it turns into [a kernel method](research-ntk-arc-cosine).

The error has to be measured on new points. With 320 units and 300 examples, the network would go through all of them exactly and still know nothing.

## Afterwards

<details>
<summary>What does the universal approximation theorem promise, and about what is it silent?</summary>

That one hidden layer with enough units comes as close as one likes to any continuous function. It does not say how many units that takes, nor whether training finds the weights.

</details>

<details>
<summary>Why are random hidden units good for one input and bad for many?</summary>

A few dozen bends cover a line. The space with many inputs is so large that the number of units would have to grow exponentially.

</details>

<details>
<summary>The hidden layer of a network is fixed. How do you find the best weights of the last layer?</summary>

With least squares. The output is linear in these weights.

</details>
