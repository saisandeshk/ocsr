---
name: ode-predator-prey
title: Why less fishing helped the sharks (predator and prey)
tags: [differential equations, systems, modeling]
difficulty: Advanced
---

## Statement

During the First World War there was little fishing in the Adriatic. Afterwards the markets of Trieste and Venice saw more sharks than before, and not more of the fish that people eat. A biologist, Umberto D'Ancona, asked the mathematician Vito Volterra, who later became his father-in-law. Volterra found the answer in two equations. It holds for every ecosystem of this kind: whoever harms both sides equally helps the prey.

Let $x$ be the number of prey and $y$ that of predators. With four positive rates $(a, b, c, d)$,

$$x' = x\,(a - b y), \qquad y' = y\,(c x - d)$$

Prey grow by themselves and are eaten when the two meet. Predators live on the prey and die without them. The numbers go up and down forever, in a closed loop.

![Two numbers over time, and against each other](plot.svg)

Write two functions. `rates` is the tuple $(a, b, c, d)$.

- `level(x, y, rates)` returns the quantity that stays the same all the time, although both numbers change:

$$V = c x - d \ln x + b y - a \ln y$$

- `once_around(x, y, rates)` follows the loop from $(x, y)$ until it is back at the start. It returns the time that this takes and the mean of $x$ and of $y$ over this time: `(period, mean_x, mean_y)`.

### Example

Two different loops with the same rates. Then the same waters with fishing: it takes 0.2 from the growth of the prey, and adds 0.2 to the death rate of the predators.

```python
calm = (1.0, 0.1, 0.02, 0.6)
for x, y in [(40, 9), (100, 10)]:
    print(*[f"{v:.4f}" for v in once_around(x, y, calm)])
fished = (0.8, 0.1, 0.02, 0.8)
print(*[f"{v:.4f}" for v in once_around(40, 9, fished)])
print(f"{level(40, 9, calm):.6f}")
```

```text output
8.1707 30.0000 10.0000
9.3730 30.0000 10.0000
7.8634 40.0000 8.0000
-2.710552
```

### Rules

- $x$ and $y$ are larger than 0, and $(x, y)$ is not the point at which nothing changes, $\left(\frac dc, \frac ab\right)$.
- Results are compared with a relative error of $10^{-5}$. A Runge-Kutta step with $h = 0.001$ is good enough. The periods in the tests are between 3 and 20.
- The mean of $x$ is $\frac1T \int_0^T x(t)\,dt$. No library for differential equations.

### Hints

<details>
<summary>Hint 1: when is the loop closed?</summary>

The loop runs around the point of rest $\left(\frac dc, \frac ab\right)$. Look from there at the current point: its direction makes one full turn. Or wait until it passes the ray through the starting point again.

</details>

<details>
<summary>Hint 2: the last step</summary>

The loop closes in the middle of a step. How large a part of this step do you need? If the direction still lacks a third of what the step would turn, take a third.

</details>

<details>
<summary>Hint 3: the means come along</summary>

You can sum up $x \cdot h$ on the way, with the mean of the values at the beginning and the end of each step. Or you find a formula for the means, and check it by the experiment.

</details>

## Theory

### What stays the same

Take the derivative of $V$ along a solution:

$$V' = \left(c - \frac dx\right) x' + \left(b - \frac ay\right) y' = (cx - d)(a - by) + (by - a)(cx - d) = 0$$

So a solution never leaves the line on which $V$ has its first value. $V$ has a single lowest point, at $\left(\frac dc, \frac ab\right)$, and grows in all directions from there. Its level lines are closed loops around this point, as on a map around a valley. The solution runs through its loop and has to come back to the start.

### Why the means do not depend on the loop

Divide the first equation by $x$: $\frac{x'}{x} = a - by$. The left side is the derivative of $\ln x$. Integrate over one period $T$. As $x$ comes back to its first value, the left side gives 0:

$$0 = \ln x(T) - \ln x(0) = aT - b \int_0^T y\,dt \quad\Rightarrow\quad \text{mean of } y = \frac ab$$

In the same way the mean of $x$ is $\frac dc$. So the means are the coordinates of the point of rest, whether the loop is small or large.

And here is Volterra's answer. Fishing makes $a$ smaller and $d$ larger. The mean number of predators, $\frac ab$, falls, and that of the prey, $\frac dc$, rises. When the fishing stopped, it was the other way around: more sharks and less prey.

## Explanation

The program measures the direction in logarithms of $x$ and $y$, relative to the point of rest. There the loops are rounder, and the direction always turns the same way: where $x$ is above its mean, $y$ grows, and so on.

$V$ is also a test for the method. In the exact solution it stays the same. With Euler's method and steps of 0.01, $V$ grows, and the loop winds outward: the computer invents animals. Runge-Kutta with small steps keeps $V$ to ten digits.

The same principle has a warning for farmers. A poison that kills pests and their enemies alike lowers the number of enemies and *raises* the mean number of pests.

The model is simple, and real animals do not follow it closely. The prey would grow forever without predators, and that never happens. With a limit for the prey, the loops become spirals that end in the point of rest.

## Afterwards

<details>
<summary>What is the mean number of predators in this model, over one period?</summary>

a/b, the growth rate of the prey divided by the rate at which predators eat. It does not depend on the size of the loop.

</details>

<details>
<summary>Why do the solutions run in closed loops?</summary>

There is a quantity that stays constant along each solution, and its level lines are closed.

</details>

<details>
<summary>Fishing takes the same share of prey and of predators. Who gains?</summary>

The prey. Their mean number d/c rises, because the death rate of the predators rises.

</details>
