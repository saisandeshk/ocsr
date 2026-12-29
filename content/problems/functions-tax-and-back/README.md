---
name: functions-tax-and-back
title: What do I have to earn to keep this much? (a function in pieces and its inverse)
tags: [functions, inverse, exact arithmetic]
difficulty: Beginner
---

## Statement

"I do not want the raise, it would put me into a higher bracket and I would take home less." Many people believe this, and the graph of the function shows that it is wrong. You write this function, and then the question the other way around: how much does one have to earn to take home a certain sum?

The tax is given by a list of steps `(start, rate)`. Each rate applies only to the part of the income between its own start and the next one. With the steps `[(0, 0), (10_000, 20%), (50_000, 40%)]`, whoever earns 60,000 pays nothing for the first 10,000, 20% of the next 40,000, and 40% of the last 10,000. Write two functions.

- `take_home(income, steps)` returns what is left of the income after the tax.
- `income_for(net, steps)` returns the income of which `net` is left. It is the inverse function: `take_home(income_for(net, steps), steps) == net`.

### Example

With these steps, 60,000 leaves 48,000. A raise of 1000 leaves 600 more.

```python
from fractions import Fraction
steps = [(0, 0), (10_000, Fraction(20, 100)), (50_000, Fraction(40, 100))]
for income in (8_000, 50_000, 60_000, 61_000):
    print(income, take_home(income, steps))
for net in (8_000, 42_000, 48_000, 50_000):
    print(net, income_for(net, steps))
```

```text output
8000 8000
50000 42000
60000 48000
61000 48600
8000 8000
42000 50000
48000 60000
50000 190000/3
```

### Rules

- The first step starts at 0, and the starts get larger from step to step. There are one or more steps.
- Rates are `int` or `Fraction`, at least 0 and less than 1. They may also fall from one step to the next.
- `income` and `net` are `int` or `Fraction` and not negative. Results are exact: `int` or `Fraction`, no floats.

### Hints

<details>
<summary>Hint 1: one step at a time</summary>

How much of the income lies in the step from $a$ to $b$? It is 0 if the income is below $a$, and $b - a$ if it is above $b$. The last step has no end.

</details>

<details>
<summary>Hint 2: the way back</summary>

Go through the same steps with the sum that you want to have. If a step is used in full, how much of it is left after the tax? As long as you want more than that, take the whole step and go on.

</details>

## Theory

### The graph has bends, but no jumps

Let step $j$ begin at $a_j$ with the rate $r_j$. For an income $x$ in this step,

$$h(x) = h(a_j) + (1 - r_j)(x - a_j)$$

So $h$, what one takes home, consists of straight pieces, and each piece starts where the one before ends. Its slope is $1 - r_j$, which is larger than 0. A function that rises on every piece and never jumps rises everywhere: more income always leaves more. In a higher step it only rises more slowly.

The error in the sentence about the raise is to apply the new rate to the whole income. Then the graph would have a jump down at each start.

### Why it can be reversed

A function has an inverse if each result comes from exactly one input. Here two different incomes never leave the same, because the function rises. And every sum of 0 or more is reached, because the last piece goes on without end.

To solve $h(x) = y$ in the right piece, one turns the line around:

$$x = a_j + \frac{y - h(a_j)}{1 - r_j}$$

The slope of the inverse is $\frac{1}{1 - r_j}$. In the graph, input and output change places, which is a reflection in the diagonal.

## Explanation

Both functions walk through the steps in the same way. One measures the steps before the tax, the other one after it. In a step of width $b - a$, exactly $(1 - r)(b - a)$ is left. So the inverse has the same shape as the function itself: it is again a line with bends.

With floats, `take_home(income_for(net))` would often miss `net` by a little. With `Fraction` it is exactly the same number, and a test can ask for equality.

Real tax laws do have jumps in some places, for example when a benefit ends as soon as one earns one unit too much. There the function falls, two incomes leave the same, and there is no inverse. People do adapt their income to such places, and one sees them in the statistics.

## Afterwards

<details>
<summary>When does a function have an inverse?</summary>

If no two inputs give the same output. A function that rises everywhere has one.

</details>

<details>
<summary>How does the graph of the inverse function look?</summary>

It is the graph of the function, reflected in the diagonal, because input and output change places.

</details>

<details>
<summary>A line has the slope 3/5. What is the slope of its inverse?</summary>

It is 5/3. What was the change of the output is now the change of the input.

</details>
