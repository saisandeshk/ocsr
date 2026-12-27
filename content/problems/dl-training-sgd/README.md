---
name: dl-training-sgd
title: Downhill, and how far in one step
tags: [deep-learning, optimizers]
difficulty: Beginner
---

## Statement

The gradient says in which direction the loss grows fastest. Training goes the other way, a little at a time:

$$w \leftarrow w - \eta \, \frac{\partial L}{\partial w}$$

How far a step goes is up to you. The learning rate $\eta$ is the one number that you will tune most often, and this problem shows why.

- `sgd_step(params, grads, lr)` takes a step for a whole network. `params` and `grads` are lists of arrays, in the same order and with the same shapes. It returns a list of new arrays.
- `descend(grad, start, lr, steps)` takes many steps and keeps the way. `grad` is a function that returns the gradient at a point, `start` is an array. The result has the shape `(steps + 1, *start.shape)`: first the start, then the point after each step.

### Example

$f(w) = 2 w^2$ has the slope $4 w$ and its lowest point at 0. A small rate gets nearer with every step. With 0.5 it jumps from one side to the other forever. With 0.6 it climbs.

```python
for lr in (0.1, 0.5, 0.6):
    path = descend(lambda w: 4 * w, np.array([1.0]), lr, 4)
    print(lr, path[:, 0].round(2))
```

```text output
0.1 [1.   0.6  0.36 0.22 0.13]
0.5 [ 1. -1.  1. -1.  1.]
0.6 [ 1.   -1.4   1.96 -2.74  3.84]
```

### Rules

- What is passed in stays as it is. Both functions return new arrays.
- `descend` asks for the gradient at every new point, once for each step.

### Hints

<details>
<summary>Hint 1: many arrays, one rule</summary>

Every weight goes against its own gradient, and nothing else. `zip` gives you the pairs.

</details>

<details>
<summary>Hint 2: the way</summary>

Keep the points in a list and turn it into an array at the end. If you write `w -= ...`, what do the points that are in the list already look like afterwards?

</details>

## Theory

### When is a step too long?

Take $f(w) = \tfrac{c}{2} w^2$, whose slope is $c\,w$. A step gives

$$w - \eta\, c\, w = (1 - \eta c)\, w$$

So every step multiplies the distance to the lowest point by $1 - \eta c$. It shrinks as long as that is between $-1$ and 1, which means $\eta < 2 / c$. With $\eta = 1 / c$ one step is enough. Between $1/c$ and $2/c$ it jumps over the lowest point each time and still gets nearer. Above $2/c$ every step leads further away.

$c$ is how strongly the loss is curved. A network has millions of directions with a curvature of their own, and the steepest one sets the limit for all. In the flat ones the steps are then tiny. That is the problem that momentum and Adam work on.

## Explanation

`param - lr * grad` makes a new array. With `param -= lr * grad` the caller's weights would change, and in `descend` all points of the way would be one and the same array.

PyTorch does change the weights in place, inside `torch.no_grad()`, because a second copy of a large network does not fit into memory. It also does not take the gradients as an argument. They are in `param.grad`, where `backward` has put them, and they stay there until `zero_grad`.

The S in SGD stands for stochastic: the gradient comes from a random batch and not from all data. It points in the right direction only on average. That adds noise to the way, and it makes a step a thousand times cheaper.

## Afterwards

<details>
<summary>The loss grows from step to step, faster and faster. What is the first thing to try?</summary>

A smaller learning rate. Above a limit, every step jumps over the lowest point and lands higher than before.

</details>

<details>
<summary>Which direction decides how large the learning rate can be?</summary>

The one with the strongest curvature. For $\tfrac{c}{2} w^2$ the limit is $2 / c$.

</details>
