---
name: ode-order-of-a-method
title: How good is a method? Measure its order (Euler and Runge-Kutta)
tags: [differential equations, numerics]
difficulty: Intermediate
---

## Statement

A differential equation $y' = f(t, y)$ says in which direction to go at every point. Euler's method believes the first direction for the whole step. The method of Runge and Kutta looks four times before it moves. Is that worth the effort? One can find out by an experiment that works for every method, and also finds mistakes in your code: halve the step and see by which factor the error falls.

The state $y$ is a list of floats, and $f(t, y)$ returns the list of their slopes. Write four functions.

- `euler(f, t, y, h)` returns the state after one step of length $h$: $\;y + h\,f(t, y)$.
- `rk4(f, t, y, h)` returns the state after one step of Runge and Kutta: $\;y + \frac h6 (k_1 + 2k_2 + 2k_3 + k_4)$ with

$$k_1 = f(t, y), \quad k_2 = f\!\left(t + \tfrac h2,\, y + \tfrac h2 k_1\right), \quad k_3 = f\!\left(t + \tfrac h2,\, y + \tfrac h2 k_2\right), \quad k_4 = f(t + h,\, y + h k_3)$$

- `solve(step, f, y, a, b, n)` starts with the state `y` at the time `a`, makes `n` equal steps, and returns the state at the time `b`. `step` is `euler`, `rk4`, or any other function of this form.
- `order(step, f, y, a, b, n, exact)` returns the measured order: $\log_2 \frac{e_n}{e_{2n}}$, where $e_n$ is the largest error of the final state after $n$ steps, over all entries of the list.

### Example

The equation $y' = y \cos t$ has the solution $e^{\sin t}$. For each number of steps, the errors of both methods at $t = 2$.

```python
from math import cos, exp, sin
f = lambda t, y: [y[0] * cos(t)]
exact = [exp(sin(2))]
for n in (10, 20, 40, 80):
    ends = [solve(step, f, [1.0], 0, 2, n)[0] for step in (euler, rk4)]
    print(n, *[f"{abs(y - exact[0]):.2e}" for y in ends])
print([round(order(step, f, [1.0], 0, 2, 80, exact), 2) for step in (euler, rk4)])
```

```text output
10 1.48e-01 1.73e-05
20 7.47e-02 1.06e-06
40 3.75e-02 6.51e-08
80 1.88e-02 4.03e-09
[1.0, 4.01]
```

### Rules

- `y` is not changed by any of the functions. The lists have one or more entries.
- `f` depends on $t$ and on $y$. Euler calls it once for each step, Runge-Kutta four times.
- `b` may be smaller than `a`. Then the steps are negative, and one goes back in time.
- Results are compared with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: a list plus a multiple of a list</summary>

You need $y + c\,k$ for lists several times. A small function of its own makes the four lines of Runge-Kutta look like the formula.

</details>

<details>
<summary>Hint 2: which time?</summary>

Step number $i$ begins at $a + i h$. If you add $h$ again and again, the rounding errors add up as well.

</details>

## Theory

### The order of a method

A method has the order $p$ if its error at the end is about $C h^p$ for small $h$. With half the step, the error is $C \left(\frac h2\right)^p$, so it falls by the factor $2^p$. The logarithm to the base 2 of this factor is $p$, and $C$ has canceled. This is why the experiment needs to know nothing about the method.

Euler has the order 1. In one step, Taylor's formula gives

$$y(t + h) = y(t) + h\,y'(t) + \frac{h^2}{2} y''(t) + \dots$$

and Euler keeps the first two terms. So one step is wrong by about $\frac{h^2}{2} y''$. There are $\frac{b-a}{h}$ steps, and together the error is proportional to $h$. One power is lost to the number of steps.

### What the four slopes do

If $f$ depends only on $t$, then $k_1$ is the slope at the beginning, $k_2 = k_3$ that in the middle, and $k_4$ that at the end. The step is then

$$\frac h6 \big( f(t) + 4 f(t + \tfrac h2) + f(t + h) \big)$$

which is Simpson's rule for an area. The weights are chosen such that also for functions of $y$ all terms up to $h^4$ agree with Taylor's formula. One step is wrong by a multiple of $h^5$, and the whole way by a multiple of $h^4$: order 4.

## Explanation

Euler with 80 steps calls $f$ 80 times and has an error of 0.019. Runge-Kutta with 20 steps also makes 80 calls and has an error of 0.000 001. That is the gain of a high order: with the same work, almost twenty thousand times more exact.

The measured order is the best test for such a program. A wrong weight or a wrong time in one of the $k$ still gives results that look right. But the order falls to 1 or 2, and one sees it at once.

If the steps get very small, the order cannot be measured anymore. Rounding errors of about $10^{-16}$ for each step take over, and with Runge-Kutta this begins after some thousand steps.

Carl Runge and Martin Kutta published the method around 1900. Programs of today estimate the error in each step by comparing two methods of different order, and choose the step themselves.

## Afterwards

<details>
<summary>A method has the order 4. What happens to its error if the step is halved?</summary>

It becomes about 16 times smaller.

</details>

<details>
<summary>How do you measure the order of a method?</summary>

Take an equation with a known solution, compute the error with n and with 2n steps, and take the logarithm to the base 2 of the quotient.

</details>

<details>
<summary>One Euler step has an error of about h². Why is the order 1 and not 2?</summary>

The number of steps is proportional to 1/h, and their errors add up.

</details>
