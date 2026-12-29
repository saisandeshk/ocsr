---
name: ode-pendulum
title: How much a clock loses if its pendulum swings wider (the exact period)
tags: [differential equations, physics, numerics]
difficulty: Advanced
---

## Statement

Galileo believed that a pendulum needs the same time for wide and for narrow swings. That is nearly true, and clocks are built on it. But a clock with swings of 10° loses 164 seconds a day against one with tiny swings. The exact period has no formula with roots and sines, and still it can be computed to 15 digits with four square roots.

A pendulum of the length $\ell$ has the angle $\theta$ against the vertical, and

$$\theta'' = -\frac g\ell \sin\theta$$

It is let go at the angle $\theta_0$, in radians, and swings to and fro. Write three functions.

- `period(length, angle)` returns the exact period by a result of Gauss:

$$T = 2\pi \sqrt{\frac{\ell}{g}} \cdot \frac{1}{M\!\left(1, \cos\frac{\theta_0}{2}\right)}$$

  $M(a, b)$ is the *arithmetic-geometric mean*: replace $a$ and $b$ by $\frac{a+b}{2}$ and $\sqrt{ab}$, again and again, until both are equal.
- `measured_period(length, angle)` finds the period by letting the pendulum swing: solve the equation in small steps and take the time.
- `seconds_lost(angle)` returns how many seconds a clock loses in a day of 86 400 seconds, if it was built for tiny swings and its pendulum swings with this angle.

### Example

A pendulum of one meter, let go at 10°, 90° and nearly at the top.

```python
from math import radians
for degrees in (10, 90, 179):
    a = radians(degrees)
    print(degrees, round(period(1, a), 9), round(measured_period(1, a), 6))
print([round(seconds_lost(radians(d)), 1) for d in (2, 5, 10, 20)])
```

```text output
10 2.009892627 2.009893
90 2.367841948 2.367842
179 7.825796838 7.825797
[6.6, 41.1, 164.5, 657.6]
```

### Rules

- $g$ is 9.81. `length` is larger than 0, and $0 < \theta_0 < \pi$.
- `period` is compared with a relative error of $10^{-12}$, `measured_period` with $10^{-6}$ for angles up to 3.1.
- `measured_period` uses neither `period` nor another formula for the time. It needs less than half a second.
- A clock counts swings. The tiny swing has the period $2\pi\sqrt{\ell/g}$. If the real one takes longer, the clock is slow by the end of the day.

### Hints

<details>
<summary>Hint 1: a quarter is enough</summary>

By symmetry, the pendulum needs a quarter of the period from the first moment to the lowest point. How do you find the time at which $\theta$ becomes 0, if that happens in the middle of a step?

</details>

<details>
<summary>Hint 2: two equations of first order</summary>

Follow the pair $(\theta, \omega)$ with $\theta' = \omega$ and $\omega' = -\frac g\ell \sin\theta$, by steps of [Runge and Kutta](ode-order-of-a-method). In the last step, you can repeat the step with a shorter $h$ until the angle is 0.

</details>

<details>
<summary>Hint 3: the clock</summary>

In a day the slow clock makes fewer swings: 86 400 divided by the real period. For each of them it counts the period for which it was built.

</details>

## Theory

### The period as an area

Multiply the equation by $\theta'$. Both sides become derivatives, and one gets what physicists call the energy: $\frac12 \theta'^2 - \frac g\ell \cos\theta$ stays constant. At the turning point $\theta' = 0$, so

$$\theta' = \pm\sqrt{\tfrac{2g}{\ell} (\cos\theta - \cos\theta_0)}$$

The time for a quarter is the area under $\frac{1}{|\theta'|}$ from 0 to $\theta_0$. With the substitution $\sin\frac\theta2 = k \sin\varphi$, where $k = \sin\frac{\theta_0}{2}$, it becomes

$$T = 4 \sqrt{\frac \ell g} \int_0^{\pi/2} \frac{d\varphi}{\sqrt{1 - k^2 \sin^2\varphi}}$$

This integral has no antiderivative made of the usual functions. For $k = 0$ it is $\frac\pi2$, and the known formula for tiny swings comes out.

### Why the two means give the area

Gauss wrote the integral as $I(a, b) = \int_0^{\pi/2} \frac{d\varphi}{\sqrt{a^2 \cos^2\varphi + b^2 \sin^2\varphi}}$, here with $a = 1$ and $b = \sqrt{1 - k^2} = \cos\frac{\theta_0}{2}$. He found a substitution that shows

$$I(a, b) = I\left(\frac{a + b}{2}, \sqrt{ab}\right)$$

So one may replace the pair as often as one likes. In the end both numbers are $M$, and the integral of the constant $\frac1M$ is $\frac{\pi}{2M}$.

The two means approach each other at an enormous speed. If they differ by a small $\delta$, the next two differ by about $\frac{\delta^2}{8a}$. So the number of right digits doubles in each round.

## Explanation

For small angles, $T \approx T_0 \left(1 + \frac{\theta_0^2}{16}\right)$. This explains the loss of the clock: it grows with the square of the angle, and twice the swing costs four times as many seconds. Christiaan Huygens knew it, and in 1657 he built the first clock with a pendulum. He also found out how to avoid the error, with curved cheeks at the thread, but it proved simpler to keep the swings small.

Near the top the period grows without limit. At 179° it is almost four times as long, as the pendulum hardly moves at first. At exactly 180° it would stand forever.

The two functions check each other. One is a formula that somebody might have copied wrongly, the other one follows the law of motion and knows nothing of Gauss. Six equal digits are good evidence for both.

## Afterwards

<details>
<summary>Does the period of a pendulum depend on how wide it swings?</summary>

Yes, a little: it is longer by a part of about θ₀²/16. For 10° this is 0.19%.

</details>

<details>
<summary>What is the arithmetic-geometric mean of two numbers?</summary>

The common limit, if one replaces both again and again by (a + b)/2 and √(ab).

</details>

<details>
<summary>Which quantity stays constant while a pendulum swings without friction?</summary>

The energy: ½θ′² − (g/ℓ) cos θ.

</details>
