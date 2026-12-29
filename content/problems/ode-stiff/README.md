---
name: ode-stiff
title: When a smooth solution explodes in the computer (stiff equations)
tags: [differential equations, numerics, stability]
difficulty: Intermediate
---

## Statement

A thermometer follows the temperature of the air within a tenth of a second, and the air changes over hours. The solution is as smooth as can be. Still, Euler's method explodes if a step is a little too long, although nothing in the solution moves that fast. Such equations are called *stiff*, and a small change in the method cures them.

The equation is

$$y' = -\lambda\,\big(y - g(t)\big)$$

with a large number $\lambda$: $y$ is pulled strongly toward a slowly moving $g(t)$. Write three functions. Both methods begin at $t = 0$ with the value `y`, make `n` steps of length `h`, and return the list of all `n + 1` values.

- `forward(rate, g, y, h, n)` uses the slope at the beginning of each step, as Euler did: $\;y_{k+1} = y_k + h \cdot \big(\text{slope at } t_k \text{ and } y_k\big)$.
- `backward(rate, g, y, h, n)` uses the slope at the end: $\;y_{k+1} = y_k + h \cdot \big(\text{slope at } t_{k+1} \text{ and } y_{k+1}\big)$.
- `largest_step(rate)` returns the step length above which `forward` explodes.

### Example

$\lambda = 50$, and $g(t) = \cos t$. With $h = 0.05$ the first method explodes. The second one does not mind, not even with a step ten times as long.

```python
from math import cos
print(largest_step(50))
for h in (0.03, 0.05):
    print(h, [round(y, 3) for y in forward(50, cos, 0, h, 200)[-3:]])
for h in (0.05, 0.5):
    print(h, [round(y, 3) for y in backward(50, cos, 0, h, round(10 / h))[-3:]])
print([round(cos(t), 3) for t in (9, 9.5, 10)])
```

```text output
0.04
0.03 [0.935, 0.945, 0.954]
0.05 [-7.347045633509813e+34, 1.102056845026472e+35, -1.6530852675397079e+35]
0.05 [-0.898, -0.874, -0.849]
0.5 [-0.899, -0.993, -0.845]
[-0.911, -0.997, -0.839]
```

### Rules

- `rate` ($\lambda$) and `h` are larger than 0, and `n` is 0 or more. `g` takes a time and returns a float.
- $y_{k+1}$ stands on both sides in `backward`. Solve the equation for it by hand. No loop that approaches the value is needed.
- Results are compared with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: solve for the new value</summary>

Write out $y_{k+1} = y_k - h\lambda\,(y_{k+1} - g(t_{k+1}))$ and bring everything with $y_{k+1}$ to one side.

</details>

<details>
<summary>Hint 2: where does the explosion come from?</summary>

Take $g = 0$. Then each step multiplies $y$ by a fixed number. What is it, and for which $h$ is its absolute value larger than 1?

</details>

## Theory

### The factor of one step

Let $g = 0$, so that $y' = -\lambda y$. The true solution $y_0\,e^{-\lambda t}$ falls, for every $\lambda > 0$. The two methods give

$$y_{k+1} = (1 - h\lambda)\, y_k \qquad \text{and} \qquad y_{k+1} = \frac{1}{1 + h\lambda}\, y_k$$

The first factor is less than $-1$ as soon as $h\lambda > 2$. Then the values change their sign in each step and grow without end. So the limit is

$$h = \frac{2}{\lambda}$$

The second factor lies between 0 and 1 for every $h > 0$. The values always fall, as they should.

With a $g$ that is not 0, the *errors* follow exactly this rule. If two solutions of the method start with different values, their difference satisfies the equation with $g = 0$. So each small error, be it only from rounding, is multiplied by the factor in every step. With $h\lambda = 2.5$ the factor is $-1.5$, and after 200 steps an error of $10^{-16}$ has become $10^{19}$.

### Why this is so annoying

After a short time, the solution follows $g$ closely, and a step of 0.5 would be short enough to describe a cosine. But `forward` has to make steps shorter than 0.04 forever, because of a movement that has long died out. If $\lambda$ is a million, it needs a million steps for two seconds.

## Explanation

Each step of `backward` solves an equation. Here this is one division. For a system of equations it is a linear system or worse, and each step costs more. That pays off when it saves thousands of steps.

`backward` never explodes, but it is not exact for that reason. Its order is 1, like that of Euler's method. With a step of 0.5 one gets the values of the cosine up to some hundredths. Programs for stiff equations combine the idea with a higher order.

Stiff equations appear wherever fast and slow processes are coupled: in chemical reactions, in electric circuits, and in the flow of heat, where small cells of a grid exchange heat quickly. If a solver takes tiny steps although the solution looks smooth, this is mostly the reason.

## Afterwards

<details>
<summary>What is a stiff equation?</summary>

One with a fast movement that dies out and a slow one that remains. Simple methods need steps for the fast one all the time, or they explode.

</details>

<details>
<summary>For which steps is Euler's method stable for y′ = −λy?</summary>

For h ≤ 2/λ. The factor of one step, 1 − hλ, must not be smaller than −1.

</details>

<details>
<summary>What is the difference between the forward and the backward method?</summary>

The first uses the slope at the beginning of the step, the second that at the end. So the second one has to solve an equation for the new value, and is stable for every step.

</details>
