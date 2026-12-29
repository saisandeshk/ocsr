---
name: trig-cordic
title: Sine and arctangent with shifts and additions only (CORDIC)
tags: [trigonometry, numerics, hardware]
difficulty: Advanced
---

## Statement

The first pocket calculators had no room for a circuit that multiplies, and still showed the sine of any angle at once. They turned an arrow, back and forth, by a fixed list of angles that get smaller and smaller. The list is chosen so well that each turn needs two shifts and three additions.

All numbers are whole numbers that stand for multiples of $2^{-40}$. So 1 is stored as `ONE = 1 << 40`. The list is $\theta_i = \arctan(2^{-i})$ for $i = 0, 1, \dots, 40$. To turn the arrow $(x, y)$ by $\pm\theta_i$, one computes

$$x' = x \mp 2^{-i} y, \qquad y' = y \pm 2^{-i} x$$

This turns the arrow exactly by the angle, and makes it longer by the factor $\sqrt{1 + 4^{-i}}$. All 41 turns together make it longer by a factor that is always the same. The number `START` is 1 divided by it.

Write two functions. The names `ONE`, `ANGLES` and `START` are ready in the starter.

- `cos_sin(angle)` returns the cosine and the sine of an angle, as whole numbers. It starts with the arrow `(START, 0)`.
- `angle_of(x, y)` returns the angle of the arrow $(x, y)$, which is $\arctan\frac{y}{x}$. It turns the arrow until it lies on the $x$ axis, and keeps account of the turns.

### Example

The cosine and the sine of 1 radian, and $\pi$ as four times the angle of a diagonal. The library is there for comparison.

```python
import math
c, s = cos_sin(ONE)
print(c / ONE, math.cos(1))
print(s / ONE, math.sin(1))
print(4 * angle_of(ONE, ONE) / ONE, math.pi)
print(angle_of(3 * ONE, -4 * ONE) / ONE, math.atan2(-4, 3))
```

```text output
0.5403023058643157 0.5403023058681398
0.841470984807529 0.8414709848078965
3.1415926536028564 3.141592653589793
-0.927295218000836 -0.9272952180016122
```

### Rules

- Inside of the functions only `+`, `-`, comparisons and shifts are allowed: no `*`, `/`, `//`, `%`, `**`, no floats and no functions from `math`.
- The angle of `cos_sin` is at most a quarter turn in either direction, in radians.
- For `angle_of`, $x$ is larger than 0, and $y$ may have either sign. The larger of the two is at least `ONE >> 4` and at most `ONE << 20`.
- The results may be off by 200 units of $2^{-40}$. A shift rounds down, and that is accurate enough.

### Hints

<details>
<summary>Hint 1: which way?</summary>

In `cos_sin`, keep the angle that is still to be turned. It gets positive and negative on the way. What does its sign say about the next step?

</details>

<details>
<summary>Hint 2: the other direction</summary>

In `angle_of`, the arrow is above or below the axis. Which sign has $y$ in each case, and which way do you turn? All 41 turns are always done, never fewer.

</details>

<details>
<summary>Hint 3: both at the same time</summary>

$x'$ and $y'$ are both computed from the old $x$ and $y$. Python assigns two names at once.

</details>

## Theory

### Why a turn costs so little

To turn an arrow by $\theta$ one computes

$$x' = x\cos\theta - y\sin\theta = \cos\theta \,(x - y\tan\theta), \qquad y' = \cos\theta \,(y + x\tan\theta)$$

The angles are chosen such that $\tan\theta_i = 2^{-i}$. A product with $2^{-i}$ is a shift. The factor $\cos\theta_i$ is left out, and this is what makes the arrow longer by $\frac{1}{\cos\theta_i} = \sqrt{1 + \tan^2 \theta_i} = \sqrt{1 + 4^{-i}}$. It does not depend on the direction of the turn. So the product over all $i$, about 1.6468, can be computed once and for all, and the arrow starts shorter by that much.

### Why every angle is reached

The angle that remains must fit into the rest of the list. This works because the list falls slowly enough: each $\theta_i$ is at most the sum of all that follow, plus the last one,

$$\theta_i \le \theta_{i+1} + \theta_{i+2} + \dots + \theta_n + \theta_n$$

since $\arctan$ is bent downward: $\arctan(2t) \le 2\arctan(t)$, so $\theta_i \le 2\theta_{i+1}$, and one can go on with one half of it. If the rest is at most $\theta_i + \dots + \theta_n + \theta_n$ before a step, turning by $\theta_i$ toward 0 leaves at most $\theta_{i+1} + \dots + \theta_n + \theta_n$. In the end at most $\theta_n = 2^{-40}$ is left. The sum of the list is about 1.743, and that is more than a quarter turn, 1.571.

So each step gives one more binary digit.

## Explanation

Both functions do the same turns. They only ask for a different sign: `cos_sin` drives the remaining angle to 0, and `angle_of` drives $y$ to 0. Stopping early when the goal is reached would be wrong, since the factor of the length counts on all 41 turns.

Every shift rounds, so each step adds an error of less than one unit, and the later turns carry it along. In the end some dozen units are wrong. A calculator does as this program does: it computes with a few digits more than it shows.

Jack Volder invented the method in 1956 for the navigation of a bomber. With a small change it gives roots, logarithms and exponentials as well. Where a multiplier is too large or needs too much power, in small sensors and radios, it is still in use.

If one can multiply and take roots, one gets the same by [halving and adding angles](trig-sine-by-halving).

## Afterwards

<details>
<summary>Why are the angles of CORDIC the arctangents of 1, 1/2, 1/4, …?</summary>

Turning by them needs a product with the tangent, and with a power of two this is a shift.

</details>

<details>
<summary>What about the factor by which each turn makes the arrow longer?</summary>

It is the same for both directions. So the product is known beforehand, and the arrow starts shorter by it.

</details>

<details>
<summary>How many steps does one more binary digit cost?</summary>

One.

</details>
