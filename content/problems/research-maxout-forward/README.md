---
name: research-maxout-forward
title: A unit that finds its own bend (maxout)
tags: [deep-learning, activations, backpropagation]
difficulty: Intermediate
---

## Statement

[ReLU](dl-activation-relu) takes the larger one of two lines: $z$ and 0. Why should one of them always be 0? A *maxout* unit has $k$ lines of its own, all of them learned, and returns the largest value:

$$y_u = \max_{j < k} \left( w_{u,j} \cdot x + b_{u,j} \right)$$

So the unit learns its activation together with its weights.

All lines of all units stand in one matrix `W` of the shape $(\text{out} \cdot k,\; D)$. The first $k$ rows belong to unit 0, the next $k$ rows to unit 1, and so on. `b` has the shape $(\text{out} \cdot k,)$, and `x` is $(N, D)$.

- `maxout_forward(x, W, b, k)` returns the outputs, $(N, \text{out})$.
- `maxout_backward(x, W, b, k, grad)` gets the gradient of the loss with respect to the outputs, $(N, \text{out})$, and returns the triple `(grad_x, grad_W, grad_b)`, with the shapes of `x`, `W` and `b`.

For each example, only the line that has won gets a gradient. The others had no effect on the output.

### Example

One unit with the lines $x$ and 0 is a ReLU, one with $x$ and $-x$ is the absolute value. After that, a unit with four lines learns the curve $x^2$. Look at the slopes that it finds.

```python
W = np.array([[1.0], [0.0], [1.0], [-1.0]])
print(maxout_forward(np.array([[-2.0], [3.0]]), W, np.zeros(4), k=2))

x = np.linspace(-1, 1, 201)[:, None]
W, b = np.random.default_rng(0).normal(size=(4, 1)), np.zeros(4)
for _ in range(5000):
    error = maxout_forward(x, W, b, 4) - x**2
    _, grad_W, grad_b = maxout_backward(x, W, b, 4, 2 * error / 201)
    W, b = W - 0.3 * grad_W, b - 0.3 * grad_b
print(W[:, 0].round(2), f"error {np.mean(error**2):.1e}")
```

```text output
[[0. 2.]
 [3. 3.]]
[ 0.51 -1.49  1.5  -0.47] error 3.6e-04
```

### Rules

- If several lines of a unit give the same largest value, the first of them wins and gets the whole gradient.
- `grad_W` and `grad_b` are sums over the batch, not means.
- `k` is at least 1. With $k = 1$ the unit is an ordinary line.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from one axis to two</summary>

`x @ W.T + b` has the shape $(N, \text{out} \cdot k)$. Which shape puts the lines of one unit on an axis of their own, so that a maximum along it is all that is left?

</details>

<details>
<summary>Hint 2: a gradient for every line, mostly 0</summary>

Make an array of zeros in the shape of the values of all lines, and write `grad` at the places of the winners. `np.put_along_axis` does that with what `argmax` returns.

</details>

<details>
<summary>Hint 3: the rest is a linear layer</summary>

Brought back to the shape $(N, \text{out} \cdot k)$, this is the gradient at the output of [a linear layer](dl-training-linear-backward).

</details>

## Theory

### Which curves can a unit draw?

The largest one of several lines is always *convex*: it bends upwards, like a bowl. And the other way round, every convex curve is as close as one likes to the largest of enough lines, for example its tangents. The four slopes of the example are close to $-1.5, -0.5, 0.5, 1.5$. Each line has taken a quarter of the way from $-1$ to 1, and its slope is that of $x^2$ in the middle of its quarter. Nobody told it to share out the work like this.

A curve that also bends downwards is the difference of two convex ones. So two maxout units and one subtraction are enough for any continuous curve.

### How fast the error falls

With $k$ lines on a range of length 2, each covers a piece of length $2/k$. There the curve is off its line by about the square of this length. So the squared error falls with $1/k^4$: twice as many lines, a sixteenth of the error.

## Explanation

The two functions share the values of all lines, brought into the shape $(N, \text{out}, k)$. The backward pass puts each gradient at the place of its winner and is then the one of a linear layer.

If the reshape has the last two axes the wrong way round, $(N, k, \text{out})$, lines of different units compete with each other. With $k = \text{out}$, the shapes do not show it.

A ReLU that is off has no gradient, and [may stay off](dl-activation-leaky-relu). In a maxout unit, some line always wins, so there is always a gradient. The price is $k$ times as many weights. The paper of 2013 used it together with [dropout](dl-training-dropout). It has become rare in large networks, since the same number of weights brings more in wider ReLU layers. Max-pooling is the same step for neighbors in a picture instead of lines of one unit.

## Afterwards

<details>
<summary>What does a maxout unit compute, and what does it learn?</summary>

The largest value of $k$ linear functions of its input. The weights and biases of all of them are learned, and with them the shape of the activation.

</details>

<details>
<summary>Which line of a maxout unit gets the gradient of an example?</summary>

Only the one with the largest value. A small change of the others would not change the output.

</details>

<details>
<summary>Which shapes can a single maxout unit take?</summary>

Convex ones, that is, those that bend upwards. ReLU and the absolute value are two of them.

</details>
