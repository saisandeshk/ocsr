---
name: problem-13-jacobian-by-finite-differences
title: How small should a small step be?
tags: [numerics, calculus, jacobian]
difficulty: Intermediate
---

## Statement

You have a function as a black box, perhaps a simulation, and need its slopes. So you go a small step to both sides and divide. How small? A step of 0.1 is too coarse. A step of $10^{-15}$ is worse: at $x = 1000$, the step vanishes in the rounding, and the slope comes out as 0. And one step for all inputs does not work if one of them is a pressure of 100,000 and the next one a share of 0.2.

For a function that takes $N$ numbers and returns $M$, all slopes together are the *Jacobian*, with a row for each output and a column for each input:

$$J_{ij} = \frac{\partial f_i}{\partial x_j} \approx \frac{f_i(x + h_j e_j) - f_i(x - h_j e_j)}{2 h_j}, \qquad h_j = \text{step} \cdot \max(1, |x_j|)$$

$e_j$ is 1 at place $j$ and 0 elsewhere. So each input gets a step that fits its size.

Write `jacobian(f, x, step=6e-6)`. `x` is $(N,)$, and `f` takes such an array and returns one of the shape $(M,)$. Return $J$, $(M, N)$.

### Example

A gas: pressure is $8.314 \cdot T / V$ for the temperature $T$ and the volume $V$, and the second output is $T \cdot V$. Then the slope of $e^x$ at 1 with different steps: the error is smallest in the middle.

```python
gas = lambda x: np.array([8.314 * x[0] / x[1], x[0] * x[1]])
print(jacobian(gas, np.array([300.0, 0.02])).round(3))
for step in (1e-2, 1e-4, 6e-6, 1e-8, 1e-12):
    off = jacobian(np.exp, np.array([1.0]), step)[0, 0] - np.e
    print(step, f"{abs(off):.0e}")
```

```text output
[[ 4.15700000e+02 -6.23550056e+06]
 [ 2.00000000e-02  3.00000000e+02]]
0.01 5e-05
0.0001 5e-09
6e-06 7e-12
1e-08 5e-09
1e-12 1e-04
```

### Rules

- `f` is called $2N$ times, once on each side for each input. Its argument is a new array, in which only the input $j$ differs from `x`.
- `x` may hold whole numbers, and is not changed.
- The tests allow a relative error of `1e-7`.

### Hints

<details>
<summary>Hint 1: which way round?</summary>

One pair of calls changes one input. Which part of the matrix does it fill, a row or a column?

</details>

<details>
<summary>Hint 2: the step that is really taken</summary>

$x_j + h_j$ is rounded. So the distance between the two points is not exactly $2 h_j$. How do you find out what it is?

</details>

## Theory

### Two errors that pull in opposite directions

The Taylor series on both sides gives

$$\frac{f(x + h) - f(x - h)}{2h} = f'(x) + \frac{h^2}{6} f'''(x) + \dots$$

This error falls with $h^2$. The other one is rounding: each value of $f$ is off by about $\epsilon |f|$, with $\epsilon \approx 10^{-16}$. The difference is divided by $2h$, so this error is about $\epsilon |f| / h$, and it grows as $h$ shrinks.

If $f$ and its derivatives are around 1, the sum $\frac{h^2}{6} + \frac{\epsilon}{h}$ is smallest for

$$h = \sqrt[3]{3 \epsilon} \approx 7 \cdot 10^{-6}$$

There the error is about $10^{-11}$. So one gets 11 digits at best, of 16.

### Why the step has to grow with x

Between 1 and 2, floats lie $2 \cdot 10^{-16}$ apart, between $10^{12}$ and $2 \cdot 10^{12}$ about $10^{-4}$. A step of $6 \cdot 10^{-6}$ is then nothing at all. Multiplied by $|x|$, it always covers the same number of floats.

## Explanation

The $\max(1, \cdot)$ is there for inputs at or near 0, for which $|x_j|$ times the step would be nothing. It assumes that a change of $6 \cdot 10^{-6}$ is small for such an input. If the input is a length of $10^{-9}$ meters, it is not. There is no way to know this from outside.

Dividing by `up[j] - down[j]` instead of $2h$ costs nothing and removes one source of rounding, the one in the step itself.

$2N$ calls are fine for ten inputs. With many inputs and one output, going [backward through the function](math-jacobian) gives all slopes at once, and with all digits. If the function has few inputs and many outputs, going forward does the same. A black box leaves only the differences.

For functions that also accept complex numbers, there is a wonderful trick: $\text{Im}\, f(x + ih) / h$ has no difference in it, so $h$ may be $10^{-100}$, and all digits are right.

## Afterwards

<details>
<summary>Why is a very small step bad for a numerical derivative?</summary>

The two values of the function agree in nearly all digits. Their difference consists of rounding errors, and these are divided by a tiny number.

</details>

<details>
<summary>Which step is good for a difference to both sides, with 64-bit numbers?</summary>

About the cube root of the precision, $6 \cdot 10^{-6}$, multiplied by the size of the input.

</details>

<details>
<summary>How many calls does it take to measure the Jacobian of a function with $N$ inputs and $M$ outputs?</summary>

$2N$ with steps to both sides. The number of outputs does not matter.

</details>
