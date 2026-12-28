---
name: dl-training-nesterov-momentum
title: Look ahead before you turn
tags: [optimization, momentum, training]
difficulty: Intermediate
---

## Statement

[Momentum](dl-training-sgd-momentum) carries a step on in the old direction, whatever the slope says. Nesterov's idea: you know already where the momentum will carry you. So measure the slope *there*, and not where you stand. Then a turn begins one step earlier.

$$v \leftarrow \beta v + \nabla f(w - \eta \beta v), \qquad w \leftarrow w - \eta v$$

In a training loop, this is awkward: the gradient is needed at a point where the weights are not. That is why programs use another form, in which the gradient is measured at the weights themselves:

$$v \leftarrow \beta v + g, \qquad w \leftarrow w - \eta\, (g + \beta v)$$

with the new $v$ on the right. The two look quite different, and yet they are the same method.

Write two functions.

`look_ahead(grad, w, lr, momentum, steps)` runs the first form from $v = 0$. `grad` takes a point $(D,)$ and returns the gradient there. Return the points *at which the gradient was measured*, $(\text{steps}, D)$.

`nesterov_step(w, g, v, lr, momentum)` takes one step in the second form. Return the pair of the new `w` and the new `v`.

### Example

The weights of the second form go exactly through the points at which the first one looks.

```python
grad = lambda w: np.array([10.0, 1.0]) * w
print(look_ahead(grad, np.array([1.0, 1.0]), 0.05, 0.9, 4).round(4))
w, v = np.array([1.0, 1.0]), np.zeros(2)
for _ in range(4):
    print(w.round(4))
    w, v = nesterov_step(w, grad(w), v, 0.05, 0.9)
```

```text output
[[ 1.      1.    ]
 [ 0.05    0.905 ]
 [-0.4025  0.7785]
 [-0.4049  0.6315]]
[1. 1.]
[0.05  0.905]
[-0.4025  0.7785]
[-0.4049  0.6315]
```

### Rules

- `grad` is called once per step.
- The arrays may have any shape in `nesterov_step`. New arrays are returned, and nothing that is passed in gets changed.
- With `momentum=0`, both are plain gradient descent.

### Hints

<details>
<summary>Hint 1: which v?</summary>

In the second form, $v$ occurs twice. In which order do you compute, and which $v$ does the step for $w$ use?

</details>

<details>
<summary>Hint 2: the first point</summary>

At the start, $v$ is 0. Where is the gradient measured first?

</details>

## Theory

### Why both are the same

Call the point at which the first form measures $p = w - \eta \beta v$, and the gradient there $g$. Let $v'$ and $w'$ be the values after the step, so $v' = \beta v + g$ and $w' = w - \eta v'$. The next point to measure at is

$$p' = w' - \eta \beta v' = w - \eta v' - \eta \beta v'$$

Now put in $w = p + \eta \beta v$. Since $\beta v - v' = -g$,

$$p' = p + \eta \beta v - \eta v' - \eta \beta v' = p - \eta g - \eta \beta v' = p - \eta\, (g + \beta v')$$

This is the second form, with $p$ in the role of the weights. So the programs keep $p$, not $w$, and call it the weights. At the end of the training $v$ is small, and the two are nearly the same.

## Explanation

What is it good for? Take one direction with the curvature $\lambda$, and a momentum that swings back and forth. With plain momentum, each swing shrinks by the factor $\sqrt{\beta}$ per step, in every direction alike. With Nesterov it is $\sqrt{\beta (1 - \eta \lambda)}$. So steep directions, which swing the most, are calmed the most. For flat ones, there is hardly a difference.

On smooth functions that curve upwards everywhere, plain steps come closer to the minimum like $1/t$, and Nesterov's method like $1/t^2$, if $\beta$ grows in the right way. No method that uses only gradients can do better in general.

With gradients from random batches the noise is larger than this effect, so the gain in training networks is modest. It costs nothing, and in PyTorch it is one word: `SGD(..., momentum=0.9, nesterov=True)`.

The usual mistake is to use the old $v$ in the second form. Then the memory lags one step behind, which is the opposite of looking ahead.

## Afterwards

<details>
<summary>What does Nesterov's momentum do differently from plain momentum?</summary>

It measures the gradient at the point to which the momentum will carry the weights.

</details>

<details>
<summary>Why do programs use another form of it?</summary>

There the gradient is measured at the weights themselves, as in any training loop. The points are the same.

</details>

<details>
<summary>In which directions does it help most?</summary>

In steep ones, where plain momentum swings back and forth.

</details>
