---
name: numpy-arange-and-linspace
title: Count in whole numbers
tags: [numpy, floating-point]
difficulty: Beginner
---

## Statement

`np.arange(1.0, 1.3, 0.1)` should stop before 1.3. It returns 1.0, 1.1, 1.2 and 1.3. Of the 100 ends 1.1, 1.2 and so on up to 11.0, 4 give such a value too many. So a program can run for months until one day an array is one longer than its neighbor. The reason is that 0.1 cannot be written exactly in binary, and a tiny error decides whether the last value is below the end or not.

Write `grid(start, stop, step)`: the values `start`, `start + step`, `start + 2 * step` and so on that come before `stop`, as an array of floats. A value that is closer to `stop` than a thousandth of a step counts as `stop`, and is left out.

### Example

The second call shows another weakness of `np.arange`: far away from 0, its steps are not quite 0.1. After 1,000,000 steps, the difference is visible.

```python
print(np.arange(1.0, 1.3, 0.1), grid(1.0, 1.3, 0.1))
for make in (np.arange, grid):
    print(f"{make(1e8, 1e8 + 100_000, 0.1)[-1]:.4f}")
print(grid(1, 0, -0.25), grid(0, 1, 0.3), grid(2, 1, 0.5))
```

```text output
[1.  1.1 1.2 1.3] [1.  1.1 1.2]
100099999.8940
100099999.9000
[1.   0.75 0.5  0.25] [0.  0.3 0.6 0.9] []
```

### Rules

- `step` can be negative. Then the values fall, and "before `stop`" means above it.
- If `stop` does not lie in the direction of `step`, or is equal to `start`, the result is empty. If `step` is 0, raise a `ValueError`.
- Each value is as exact as `start + i * step` computed for its own number `i`. Errors must not add up.
- No loops, and no `np.arange` with a step that is not a whole number.

### Hints

<details>
<summary>Hint 1: how many, and not how far</summary>

If you know how many values there are, the rest is one line. How many steps fit between `start` and `stop`?

</details>

<details>
<summary>Hint 2: 2.9999999 and 3.0000001</summary>

Both of these mean three steps, and so three values. 3.4 steps mean four values: 0, 1, 2 and 3. Which way of rounding does this, and what do you have to take off before?

</details>

## Explanation

There is one place where a tiny error can do harm, namely the number of values. So it gets the tolerance, and everything after it counts in whole numbers, which are exact.

The values are computed as `start + i * step`, each for itself. Adding the step again and again collects an error in each round: 0.1 added a million times gives 100000.00000133. `np.arange` does not add up, but it takes the difference of its first two values as the step. Near $10^8$, floats lie about 0.000000015 apart, so this difference is not quite 0.1, and a million steps make 0.006 out of it.

A thousandth of a step is a decision, not a law. It has to be much larger than the rounding errors and much smaller than anything you mean. It is measured in steps and not as a fixed 0.001, since a step can be a billionth or a million.

In practice, use `np.arange` for whole numbers and `np.linspace(start, stop, count)` for the rest. There you say how many values you want, and nothing is left to rounding. If you think in steps, compute the count first, as here. The numpy documentation also recommends `linspace` for steps that are not whole numbers.

The same mistake hides in `while t < end: t += dt`, and in every comparison of floats with `==`.

## Afterwards

<details>
<summary>Why can np.arange with a step of 0.1 return one value too many?</summary>

0.1 is not exact in binary. A tiny error decides whether the last value still lies before the end.

</details>

<details>
<summary>How do you make evenly spaced floats without surprises?</summary>

Decide on the number of values first, as a whole number, and compute each as start + i * step, or use np.linspace.

</details>
