---
name: trig-sine-by-halving
title: A table of sines without a sine (halving and adding angles)
tags: [trigonometry, numerics]
difficulty: Intermediate
---

## Statement

How does one find the sine of 1° without a calculator? Ptolemy did it in the second century: he started from angles that everybody knows, halved them, and added them. Nothing more than $+$, $-$, $\times$, $/$ and square roots is needed, and it works for every angle.

A direction is stored as the point `(c, s)` on the circle with radius 1, so $c$ is its cosine and $s$ its sine. Write three functions.

- `add(p, q)` returns the point for the sum of the two angles:

$$(c_1 c_2 - s_1 s_2,\;\; s_1 c_2 + c_1 s_2)$$

- `halve(p)` returns the point for half of the angle. The angle of `p` is larger than 0 and at most half a turn.
- `point(turn)` returns the point for an angle that is given as a fraction of a full turn, so `point(0.25)` is `(0, 1)`. Get it from the half turn $(-1, 0)$ with `add` and `halve`.

### Example

The sines of 30°, 45° and 1°. Then a half turn is halved again and again. The point comes close to $(1, 0)$, and its height, times the number of such pieces in half a turn, comes close to $\pi$.

```python
for turn in (1 / 12, 1 / 8, 1 / 360):
    print(f"{point(turn)[1]:.12f}")
p = (-1.0, 0.0)
for k in range(1, 41):
    p = halve(p)
    if k % 10 == 0:
        print(k, p[1] * 2**k)
```

```text output
0.500000000000
0.707106781187
0.017452406437
10 3.1415877252771596
20 3.1415926535850938
30 3.1415926535897944
40 3.1415926535897944
```

### Rules

- Use no function of the library but `math.sqrt`, and no stored value of $\pi$.
- `0 <= turn < 1`, a float. Results may be off by $10^{-12}$ at most.
- The sine from `halve` has to keep its digits also for very small angles: its *relative* error is at most $10^{-12}$, even after 200 halvings.

### Hints

<details>
<summary>Hint 1: two unknowns, two equations</summary>

Let $(c', s')$ be the point for half of the angle. Added to itself it gives $(c, s)$. Write this down with the formula of `add`, and use $c'^2 + s'^2 = 1$ to get rid of $s'$ in the first equation.

</details>

<details>
<summary>Hint 2: small angles</summary>

$\sqrt{(1 - c)/2}$ is also the sine of the half angle. What is $1 - c$ in floats, when $c$ is so close to 1 that the difference is lost? The second equation gives $s'$ in another way. Only for the half turn itself, where $c' = 0$, you need a separate line.

</details>

<details>
<summary>Hint 3: which pieces?</summary>

Write the fraction in the binary system: $0.101_2 = \frac12 + \frac18$. Which angles have to be added? You get the next binary digit when you multiply the fraction by 2.

</details>

## Theory

### Adding is turning

Let $p = (c_1, s_1)$ be the point for the angle $\alpha$. A quarter turn further is the point $(-s_1, c_1)$. Now turn the whole picture by $\alpha$. The point $(1, 0)$ goes to $p$, and $(0, 1)$ goes to $(-s_1, c_1)$. The point $(c_2, s_2)$ is $c_2 \cdot (1, 0) + s_2 \cdot (0, 1)$, so it goes to

$$c_2 \cdot (c_1, s_1) + s_2 \cdot (-s_1, c_1) = (c_1 c_2 - s_1 s_2,\; s_1 c_2 + c_1 s_2)$$

This is the point for $\alpha + \beta$, because turning adds the angles.

### Halving

With $\alpha = \beta$ one has $c = c'^2 - s'^2 = 2c'^2 - 1$ and $s = 2 s' c'$. Up to a half turn, $c'$ is not negative. So

$$c' = \sqrt{\frac{1 + c}{2}}, \qquad s' = \frac{s}{2c'}$$

In both formulas, positive numbers are added, multiplied and divided. None of these steps makes a relative error large.

$1 - c$ is different. For an angle $x$ it is about $\frac{x^2}{2}$. When $x$ is smaller than about $10^{-8}$, the closest float to $c$ is 1 itself, and the difference is 0.

### Every angle is a sum of halves

The binary digits of the fraction say which of the angles $\frac12, \frac14, \frac18, \dots$ of a turn to add. A float has at most 53 binary digits that count, so at most 53 additions are needed, and the result is as exact as the floats allow.

## Explanation

`point` walks through the binary digits of `turn`. In each round it doubles the fraction. If the result is 1 or more, the digit is 1, and the current piece is added. Then the piece is halved. Doubling a float and subtracting 1 are exact, so no digit is lost on the way.

Ptolemy's table had steps of half a degree. With halving one gets from 12° to 6°, 3°, 1.5° and 0.75°, but 1° is a third of 3°, and thirds cannot be constructed with square roots alone. He put it between two values that he could compute. Here this is no obstacle: $\frac{1}{360}$ is approached by halves as closely as one wants.

Computers today use polynomials for the sine, on a short interval around 0. All other angles are brought there with the same formulas as here. A processor without multiplication can do it by [turning in steps that need only shifts](trig-cordic).

## Afterwards

<details>
<summary>What are the sine and the cosine of a sum of two angles?</summary>

sin(α + β) = sin α cos β + cos α sin β, and cos(α + β) = cos α cos β − sin α sin β.

</details>

<details>
<summary>Why is 1 − cos x a bad way to compute with a small angle x?</summary>

The cosine is so close to 1 that a float cannot store the difference. Use 2 sin²(x/2), which is the same number.

</details>

<details>
<summary>How do you get the cosine of half an angle from the cosine of the angle?</summary>

cos(x/2) = √((1 + cos x)/2), as long as x is at most half a turn.

</details>
