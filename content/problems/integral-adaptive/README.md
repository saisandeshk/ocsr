---
name: integral-adaptive
title: Look closely only where it is difficult (adaptive Simpson)
tags: [integrals, numerics, recursion]
difficulty: Intermediate
---

## Statement

To add up an area with a computer, one looks at the function in some places. If one spreads these evenly, most of them are wasted where the function is smooth, and too few stand where it bends sharply. It is better to let the program find out for itself where it has to look more closely. All that it needs is an estimate of its own error.

Simpson's rule replaces $f$ on the interval from $a$ to $b$ by the parabola through the two ends and the middle $m$:

$$S(a, b) = \frac{b - a}{6} \big( f(a) + 4 f(m) + f(b) \big)$$

Compute it for the whole interval and for both halves. If the sum of the two halves hardly differs from the whole, it is good enough. If it does not, treat each half on its own in the same way.

Write the function `integrate(f, a, b, tolerance)`, which returns $\int_a^b f(x)\,dx$ with an error of about `tolerance` at most.

### Example

$\sqrt x$ is steep at 0, and the area from 0 to 1 is $\frac23$. The program needs few values and puts most of them near 0. Below is Simpson's rule with the same number of evenly spread values.

```python
from math import sqrt
seen = []
def f(x):
    seen.append(x)
    return sqrt(x)
print(abs(integrate(f, 0, 1, 1e-9) - 2 / 3) < 1e-9)
print(sum(x < 0.001 for x in seen) / len(seen) > 0.3)
n = len(seen) // 2 * 2
rest = sum((4 if i % 2 else 2) * sqrt(i / n) for i in range(1, n))
print(f"{(0 + rest + 1) / (3 * n) - 2 / 3:.1e}")
```

```text output
True
True
-6.2e-06
```

### Rules

- $a < b$, and `tolerance` is at least $10^{-10}$. In the tests, an error of ten times the tolerance is still accepted.
- `f` may be called at most 6000 times. So do not compute a value twice that you already have.
- `f` is continuous, but it may have corners, or a vertical tangent as $\sqrt x$ has at 0.
- Beware: some functions are 0 at both ends, in the middle and at the quarters, and are not 0 in between.
- No integration from a library.

### Hints

<details>
<summary>Hint 1: how large is the error?</summary>

Simpson's error for one interval is proportional to the fifth power of its width. How does the error of the two halves together compare with that of the whole? And what does the difference of the two results say then?

</details>

<details>
<summary>Hint 2: what to pass on</summary>

An inner function can take the ends, the middle, the three values and the result of the interval. Then each call needs only two new values.

</details>

<details>
<summary>Hint 3: the beginning</summary>

If you start with several intervals in place of one, it is much harder to fool the program. Each of them gets its share of the tolerance.

</details>

## Theory

### An error that estimates itself

For a smooth function, Simpson's rule on an interval of width $w$ has the error $c\,w^5$, where $c$ depends on the fourth derivative and hardly changes over a short interval. Call the exact area $I$, the result for the whole $S_1$, and the sum of the two halves $S_2$. Then

$$I - S_1 \approx c\,w^5, \qquad I - S_2 \approx 2c \left(\frac w2\right)^5 = \frac{c\,w^5}{16}$$

Subtract the two: $S_2 - S_1 \approx \frac{15}{16}\,c\,w^5$. So the unknown error of $S_2$ can be read off from two known numbers:

$$I - S_2 \approx \frac{S_2 - S_1}{15}$$

If this is less than the tolerance, one stops. And since the error is known, one can add it: $S_2 + \frac{S_2 - S_1}{15}$ is better still.

### Why the tolerance is halved

If each half may be wrong by half of the tolerance, the whole is wrong by the tolerance at most. Near a point like 0 for $\sqrt x$, the intervals get narrower and narrower. Their error falls faster than the tolerance that they are allowed, so the recursion comes to an end there too.

## Explanation

The function calls itself with the values that it has already computed. So each step costs two new values, and none is computed twice.

The estimate is not a proof. It relies on the fourth derivative changing slowly, and it looks at the function in a few places only. $\sin^2(4\pi x)$ is 0 at $0, \frac14, \frac12, \frac34, 1$. A program that begins with the whole interval from 0 to 1 sees five zeros and returns 0, with an estimated error of 0. The area is $\frac12$. Ten parts at the beginning help here, but for every such program there is a function that fools it. A [sum with a guarantee](integral-between-two-sums) needs to know more about the function.

A second stopping rule is needed at a jump or at rounding: if the interval has become so narrow that its middle can hardly be told from its ends, one has to stop in any case.

The libraries work on the same plan, with better rules than Simpson's. The routine behind `scipy.integrate.quad` uses 21 points for each interval and always divides the one with the largest error.

## Afterwards

<details>
<summary>What is Simpson's rule for the interval from a to b?</summary>

(b − a)/6 · (f(a) + 4 f(m) + f(b)), where m is the middle.

</details>

<details>
<summary>How can a program estimate the error of its own integral?</summary>

It computes the result with two different widths. From their difference and the known power of the width follows the error: for Simpson, a fifteenth of the difference.

</details>

<details>
<summary>What can go wrong with such an estimate?</summary>

The function may do something between the places at which one has looked. No number of values rules that out.

</details>
