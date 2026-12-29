---
name: ode-chaos
title: Why the forecast ends (chaos loses one digit after the other)
tags: [chaos, numerics, exact arithmetic]
difficulty: Intermediate
---

## Statement

The rule $x \mapsto 4x(1 - x)$ has no randomness in it and fits on one line. After 60 steps, a computer that starts with $x = 0.3$ has not a single right digit left. Nothing is wrong with the computer. A tiny error, in the 17th digit of the start, doubles in every step until it has eaten everything. This is what limits the weather forecast, and you can compute how many digits a forecast costs.

Write three functions.

- `orbit(x, steps)` returns the value after so many steps, computed with floats.
- `forecast(x, steps)` returns the right value, as a float whose error is at most $10^{-12}$. The start is a `Fraction`.
- `bits_lost(r, x, steps)` measures how many binary digits are lost in each step for the rule $x \mapsto r x (1 - x)$, on average: the mean of $\log_2 |r (1 - 2x)|$ over the first `steps` values of $x$, beginning with the start.

### Example

After 40 steps, four digits of the floats are still right, and after 50 hardly one. In the last line, $r = 4$ loses one bit in each step. For $r = 3.2$ the number is negative: errors die out.

```python
from fractions import Fraction
for n in (10, 40, 50, 60, 1000):
    print(f"{n:5} {orbit(0.3, n):.10f} {forecast(Fraction(3, 10), n):.10f}")
print(round(bits_lost(4, 0.3, 100_000), 2), round(bits_lost(3.2, 0.3, 1000), 2))
```

```text output
   10 0.0434218534 0.0434218534
   40 0.7556601483 0.7556154233
   50 0.9921866548 0.9800275233
   60 0.2078072008 0.4038360966
 1000 0.1540402163 0.3352748289
1.0 -1.3
```

### Rules

- The start lies between 0 and 1. For `forecast` it is an exact fraction such as $\frac{3}{10}$, and the floats for `orbit` and `bits_lost`.
- `forecast` is called with up to 2000 steps and needs less than a second. A result with too few digits is off by any amount, so make sure of the number of digits. Exact fractions do not work: in each step they get twice as long.
- In `orbit`, compute `4 * x * (1 - x)` in this order.
- In the tests of `bits_lost`, $x$ is never exactly $\frac12$.

### Hints

<details>
<summary>Hint 1: how many digits are enough?</summary>

If $x$ is wrong by $e$, how wrong is $4x(1 - x)$ at most? The slope of the rule is $4 - 8x$. What is its largest absolute value between 0 and 1? So with $n$ steps to go, how small must the error be at the start?

</details>

<details>
<summary>Hint 2: whole numbers as long numbers with a point</summary>

Store $x$ as the whole number $\lfloor x \cdot 2^k \rfloor$ with a large $k$. A product of two such numbers has $2^{2k}$ in it. Python's whole numbers can be as long as you like.

</details>

## Theory

### How an error grows

If $x$ is off by a small $e$, then $f(x)$ is off by about $f'(x)\,e$. After many steps, the first error has been multiplied by all the slopes on the way,

$$|e_n| \approx |f'(x_0)| \cdot |f'(x_1)| \cdots |f'(x_{n-1})| \cdot |e_0|$$

The logarithm to the base 2 of this product, divided by $n$, is the number of bits that are lost in each step. It is called the *Lyapunov exponent*. If it is positive, errors grow exponentially. An error of $2^{-54}$ in the start reaches the size of the whole interval after about 54 steps.

### Why it is exactly one bit

For $r = 4$ there is a way to see through the rule. Write $x = \sin^2(\pi\varphi)$. Then

$$4x(1 - x) = 4 \sin^2(\pi\varphi) \cos^2(\pi\varphi) = \sin^2(2\pi\varphi)$$

So a step only doubles the angle $\varphi$. In the binary system, doubling moves all digits by one place to the left, and the digit before the point no longer matters. Each step throws away the first digit and brings the next one to the front. The digit number 60 of the start decides where one is after 60 steps. If the start is known to 54 digits, then nobody can know.

### Enough digits for a forecast

The slope of the rule is at most 4 in absolute value. So one step multiplies an error by at most 4 and adds a new one from rounding. If one computes with $2n + 60$ binary digits, the error after $n$ steps is certainly below $2^{-50}$.

## Explanation

`forecast` computes with whole numbers that stand for multiples of $2^{-k}$. The bound with the factor 4 is generous, because on average the factor is 2. In return, it is certain.

One cannot escape by buying a better computer. Twice as many digits give twice as many steps, not more. For the weather, the errors of the measurements double in one to two days. So ten times better measurements give only some days more. Edward Lorenz found this in 1961, when he typed in 0.506 in place of 0.506127 to repeat a run of his model, and got a different weather.

But the *average* over many steps does not suffer. The float orbit is wrong at each step after 60, and still spends as much time in each part of the interval as the true one. This is the difference between weather and climate.

For $r = 3.2$, all orbits end in the same cycle of two values. There, errors get smaller by themselves, and floats are right forever.

## Afterwards

<details>
<summary>What does it mean that a system is chaotic?</summary>

Tiny differences at the start grow exponentially. The rule is fixed, and still a forecast is possible only for a limited time.

</details>

<details>
<summary>How many decimal digits does one lose in 100 steps of x ↦ 4x(1 − x)?</summary>

About 30. It is one binary digit in each step, and that is 0.30 of a decimal one.

</details>

<details>
<summary>What does a negative Lyapunov exponent say?</summary>

Errors shrink. Different starts come together, and the forecast is good forever.

</details>
