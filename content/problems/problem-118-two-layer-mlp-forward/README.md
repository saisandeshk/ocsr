---
name: problem-118-two-layer-mlp-forward
title: A network through any points
tags: [neural-networks, forward-pass, relu]
difficulty: Intermediate
---

## Statement

Two layers with a bend between them can draw every curve, as closely as one likes. That sounds like magic, and yet one can build such a network by hand, without any training.

The first layer computes $H$ numbers from each input, and cuts off what is negative. The second one mixes them:

$$h = \max(0,\; W_1 x + b_1), \qquad \hat y = W_2 h + b_2$$

Write two functions.

`forward(X, W1, b1, W2, b2)` runs the network for all rows of `X`, $(N, D)$, at once. `W1` is $(H, D)$, `b1` is $(H,)$, `W2` is $(K, H)$ and `b2` is $(K,)$. Return the pair of the hidden numbers, $(N, H)$, and the outputs, $(N, K)$.

`through_points(xs, ys)` builds a network with one input and one output that passes through all given points, and runs in a straight line from each one to the next. `xs`, $(P,)$, increases, and `ys` is $(P,)$. Return `(W1, b1, W2, b2)` with $H = P - 1$.

### Example

A roof: up from 0 to 2, and down again at twice the slope. The network passes through the corners and lies on the lines between them.

```python
weights = through_points(np.array([0.0, 2.0, 3.0]), np.array([0.0, 4.0, 0.0]))
x = np.array([-1.0, 0.0, 1.0, 2.0, 2.5, 3.0])
hidden, y = forward(x[:, None], *weights)
print(hidden)
print(y[:, 0])
```

```text output
[[0.  0. ]
 [0.  0. ]
 [1.  0. ]
 [2.  0. ]
 [2.5 0.5]
 [3.  1. ]]
[0. 0. 2. 4. 2. 0.]
```

### Rules

- To the left of the first point, the network returns the first value.
- To the right of the last point, anything is allowed.
- $P$ is at least 2. The arrays may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: the rows are the examples</summary>

$W_1 x$ is meant for one column $x$. With the examples in the rows of `X`, which product gives $(N, H)$?

</details>

<details>
<summary>Hint 2: what one hidden number can do</summary>

$\max(0, x - 2)$ is flat up to 2 and rises from there on. If you add three times this to a line, what happens to the line at 2?

</details>

<details>
<summary>Hint 3: the weights of the second layer</summary>

Between the points $i$ and $i + 1$, all bends up to $i$ are active, and their slopes add up. What does the new one have to contribute so that the sum is right?

</details>

## Theory

### Every hidden number is a bend

Let hidden number $i$ be $\max(0, x - x_i)$: weight 1, and the bias $-x_i$. It does nothing to the left of $x_i$, and adds a slope of 1 to the right of it. With the weight $c_i$ in the second layer, it adds $c_i$.

Between $x_i$ and $x_{i+1}$ the line should have the slope

$$s_i = \frac{y_{i+1} - y_i}{x_{i+1} - x_i}$$

There the active bends contribute $c_0 + c_1 + \dots + c_i$. So $c_0 = s_0$, and every further one contributes the *change* of the slope, $c_i = s_i - s_{i-1}$. The bias $b_2 = y_0$ sets the start.

### Why that is enough for every curve

Take points on any smooth curve, closer and closer together. The straight pieces between them come as near to the curve as one likes. Halving the distances needs twice as many hidden numbers, and makes the error four times smaller. For several inputs the same holds, with much more effort. This is the *universal approximation theorem*.

## Explanation

Without the $\max$, two layers are one: $W_2 (W_1 x + b_1) + b_2$ is again a matrix times $x$ plus a constant. The bend is what makes a second layer worth having.

The theorem says that good weights exist. It does not say that training finds them, or that the network is right between the points. This network goes through all points, including those with errors in them.

Training places the bends by itself, where the data need them. That is the difference to a table with fixed corners. Deep networks reuse their bends: each layer folds the input, and a fold in one layer is copied by all folds before it. So the number of straight pieces can grow exponentially with the depth, and only in proportion to the width.

In PyTorch, `nn.Linear(D, H)` stores its weights as $(H, D)$ and computes `x @ weight.T + bias`, as here.

## Afterwards

<details>
<summary>Why does a network need something like $\max(0, \cdot)$ between two linear layers?</summary>

Without it, both layers together are one linear layer.

</details>

<details>
<summary>What does one hidden number of a network with one input add to its output?</summary>

A bend: from one point on, the slope changes by a fixed amount.

</details>

<details>
<summary>What does the universal approximation theorem promise, and what does it leave open?</summary>

That one hidden layer with enough numbers can come as close as one likes to a continuous function. Not that training finds the weights, nor how many numbers it takes.

</details>
