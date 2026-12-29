---
name: ode-cellar
title: Seven meters down it is winter in July (the heat equation)
tags: [partial differential equations, numerics, physics]
difficulty: Advanced
---

## Statement

Why does one dig a wine cellar? The heat of the summer needs time to go down into the ground. On the way it fades, and in seven meters it arrives half a year late, when there is winter above. All of this follows from one rule, repeated for every layer of the ground: a layer gets warmer if its neighbors are warmer than itself on average.

The temperature $u$ depends on the time $t$ and the depth $z$, and $u_t = D\,u_{zz}$, with a number $D$ that says how well the ground conducts. A computer cuts the depth into layers of thickness $\Delta z$ and the time into steps $\Delta t$. With $r = \frac{D\,\Delta t}{(\Delta z)^2}$, one step for an inner layer is

$$u_i^{\text{new}} = u_i + r\,(u_{i-1} - 2u_i + u_{i+1})$$

Write three functions.

- `step(u, r)` returns the temperatures of all layers after one step, as a new list. The first and the last one stay as they are.
- `ground(surface, layers, r, steps)` starts with `layers` layers of temperature 0. In each step `k = 0, 1, ...` it first sets the top layer to `surface(k)` and then makes one step. It returns the last list.
- `opposite_depth(diffusivity, period)` returns the depth at which a wave of temperature with this period arrives half a period late.

### Example

A year is 1000 steps, and $r = 0.4$. After five and a half years it is winter above. The deeper layers are in a different season. The last line is for ordinary soil, $D = 5 \cdot 10^{-7}$ m²/s, first for a year and then for a day.

```python
from math import cos, pi
u = ground(lambda k: 10 * cos(2 * pi * k / 1000), 120, 0.4, 5500)
print([round(u[i], 2) for i in (0, 10, 20, 35, 50)])
day = 24 * 3600
print([round(opposite_depth(5e-7, time), 2) for time in (365.25 * day, day)])
```

```text output
[-10.0, -2.61, 0.34, 0.45, 0.03]
[7.04, 0.37]
```

### Rules

- $0 < r \le \frac12$ in most tests. For a larger $r$ the same rule is used, and the numbers explode: a test looks for that.
- `u` has at least two entries and is not changed. With `steps = 0`, `ground` returns zeros.
- All temperatures are measured from the mean of the year.
- For `opposite_depth` the ground has no lower end, and the wave has been running for a long time.

### Hints

<details>
<summary>Hint 1: old and new</summary>

Every new value is computed from three *old* ones. What goes wrong if you write the new values into the same list?

</details>

<details>
<summary>Hint 2: the depth of the opposite season</summary>

Try a wave that fades with the depth: $u = e^{-z/d} \cos(\omega t - z/d)$. For which $d$ does it satisfy $u_t = D\,u_{zz}$? At which depth has the angle changed by half a turn?

</details>

## Theory

### From the neighbors to the equation

In a time $\Delta t$, heat flows between two layers in proportion to the difference of their temperatures. Layer $i$ gains from above in proportion to $u_{i-1} - u_i$, and from below in proportion to $u_{i+1} - u_i$. The sum is $u_{i-1} - 2u_i + u_{i+1}$. Divided by $(\Delta z)^2$, it tends to the second derivative $u_{zz}$ for thin layers.

One can write the step as a mean, $r\,u_{i-1} + (1 - 2r)\,u_i + r\,u_{i+1}$. For $r \le \frac12$, no weight is negative. So no new value is above the largest or below the smallest old one, and nothing can explode. For $r > \frac12$, a zigzag $+1, -1, +1, \dots$ is multiplied by $1 - 4r < -1$ in each step and grows. This is a strict rule for the time step: layers of half the thickness need four times as many steps.

### The wave in the ground

Put $u = e^{-z/d} \cos(\omega t - z/d)$ into the equation. The derivative by $t$ is $-\omega\, e^{-z/d} \sin(\omega t - z/d)$. Two derivatives by $z$ give $-\frac{2}{d^2}\, e^{-z/d} \sin(\omega t - z/d)$. Both sides agree if

$$\omega = \frac{2D}{d^2}, \qquad d = \sqrt{\frac{2D}{\omega}} = \sqrt{\frac{D P}{\pi}}$$

with the period $P = \frac{2\pi}{\omega}$. The wave is late by the angle $\frac zd$. That is half a turn at $z = \pi d = \sqrt{\pi D P}$. There its height is $e^{-\pi} = 0.043$ of the height at the surface.

So the seasons are exchanged at seven meters, but hardly anything is left of them: 10 degrees above are 0.4 degrees below.

## Explanation

In the example, $d = \sqrt{\frac{0.4 \cdot 1000}{\pi}} = 11.3$ layers. In layer 35 the sign is the opposite of that at the surface, and the value is about 4% of it.

The fast wave of day and night has the same law with a period 365 times shorter. It gets $\sqrt{365} \approx 19$ times less deep, about 12 centimeters for the depth $d$. That is why a cave has the same temperature day and night, and a cellar needs only some meters of soil against the seasons.

Joseph Fourier worked this out around 1820, with the measurements of thermometers in the ground. He had written a book about heat, and the idea of adding up waves of different periods comes from it.

The step is Euler's method for many equations at the same time, one for each layer. Its limit $r \le \frac12$ is that of a [stiff equation](ode-stiff): the zigzag dies out quickly, and it dictates the step.

## Afterwards

<details>
<summary>What does the heat equation say, in words?</summary>

A place gets warmer if it is colder than the mean of its surroundings, in proportion to the difference.

</details>

<details>
<summary>How small must the time step be if the layers are made half as thick?</summary>

Four times smaller, since D·Δt/Δz² must stay at most ½.

</details>

<details>
<summary>Why does one feel nothing of the daily wave in a cellar, and little of the yearly one?</summary>

A wave fades within a depth proportional to the root of its period. The daily one is gone after some decimeters, the yearly one after some meters.

</details>
