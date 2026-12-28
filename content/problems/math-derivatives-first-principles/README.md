---
name: math-derivatives-first-principles
title: The slope between two points
tags: [math, derivatives, numerics]
difficulty: Beginner
---

## Statement

The derivative of a function is its slope at one point. A computer cannot look at a single point. It can take two points close together and compute the slope of the line through them.

Write both ways to choose the two points:

- `forward_difference(f, x, eps=1e-5)` takes $x$ and a point a little to the right: $\frac{f(x + \varepsilon) - f(x)}{\varepsilon}$
- `central_difference(f, x, eps=1e-5)` takes one on each side: $\frac{f(x + \varepsilon) - f(x - \varepsilon)}{2 \varepsilon}$

`f` is a function of one number. Both return a number.

The formulas are short. The question is which $\varepsilon$ to take, and the answer is not "as small as possible". Run the example, and look at where the errors begin to rise again.

### Example

The sine at 1. Its slope there is $\cos 1$.

```python
import math

for eps in (1e-1, 1e-3, 1e-5, 1e-8, 1e-12):
    ahead = abs(forward_difference(math.sin, 1.0, eps) - math.cos(1.0))
    both = abs(central_difference(math.sin, 1.0, eps) - math.cos(1.0))
    print(f"{eps:.0e}   {ahead:.0e}   {both:.0e}")
```

```text output
1e-01   4e-02   9e-04
1e-03   4e-04   9e-08
1e-05   4e-06   1e-11
1e-08   3e-09   3e-09
1e-12   4e-05   1e-05
```

### Rules

- `eps` is above 0.
- `f` is called exactly twice by each function.

### Hints

<details>
<summary>Hint 1: the distance of the two points</summary>

A slope is the difference in height divided by the distance. How far are the two points of the central difference apart?

</details>

## Theory

### Why the central one is so much better

Close to $x$, a smooth function is

$$f(x + \varepsilon) = f(x) + \varepsilon f'(x) + \frac{\varepsilon^2}{2} f''(x) + \frac{\varepsilon^3}{6} f'''(x) + \dots$$

Put into the forward formula, $f'(x)$ comes out, and an error of about $\frac{\varepsilon}{2} f''(x)$. For the left point the signs alternate. In the central formula, the terms with $\varepsilon^2$ cancel, and an error of about $\frac{\varepsilon^2}{6} f'''(x)$ is left. With $\varepsilon = 10^{-3}$ that is a millionth in place of a thousandth, for the same two calls. In the table you see it: each step to the right by a factor of 100 improves the first column by 100 and the second by 10,000.

### Why smaller is not better

A float has about 16 digits. For $\varepsilon = 10^{-12}$, the two heights agree in the first 12 of them, and the difference has only 4 good digits left. Then it is divided by a tiny number, which makes the error large.

So there are two errors. One shrinks with $\varepsilon$, the other grows. The best place is about $10^{-8}$ for the forward and $10^{-5}$ for the central difference: the root and the third root of $10^{-16}$.

## Explanation

The central difference divides by `2 * eps`. Dividing by `eps` gives twice the slope, a mistake that is found at once if one tries a function with a known slope, such as $x^2$.

Deep learning uses neither of the two for training: a model with a billion weights would need a billion pairs of runs for a single step. Backpropagation gets all derivatives from one run forward and one back, and exactly. But a derivative that somebody has worked out on paper is *checked* with the central difference. This finds a wrong sign in a minute.

If the numbers are 32-bit floats, as in most networks, only 7 digits are there. A good $\varepsilon$ is then about $10^{-2}$, and checks should be done with 64 bits.

## Afterwards

<details>
<summary>Why is the central difference better than the forward one for the same step?</summary>

The errors on the two sides cancel for the most part. What is left shrinks with the square of the step.

</details>

<details>
<summary>Why does the result get worse if the step is too small?</summary>

The two values then agree in nearly all of their 16 digits, and their difference has only a few good ones left.

</details>

<details>
<summary>What are numerical derivatives used for in deep learning?</summary>

To check derivatives that were worked out by hand. For training they are far too slow: one needs two runs for each weight.

</details>
