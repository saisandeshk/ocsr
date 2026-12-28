---
name: problem-11-finite-difference-derivative
title: A number that knows its slope
tags: [calculus, automatic-differentiation]
difficulty: Intermediate
---

## Statement

[Two points close together](math-derivatives-first-principles) give the slope of a function up to a rounding error. There is a way without any error and without choosing a distance: let every number carry its own slope with it. If a calculation knows how to pass on the slope for `+`, `*` and a few functions, then the slope of the whole result comes out by itself, for any program.

Write the class `Dual`. `Dual(value, slope)` stands for a number that changes by `slope` when the input changes by 1. For $a = (v, s)$ and $b = (u, r)$, the rules are

$$a + b = (v + u,\ s + r), \qquad a \cdot b = (v u,\ s u + v r), \qquad \frac{a}{b} = \left(\frac{v}{u},\ \frac{s u - v r}{u^2}\right)$$

and for a function $f$ applied to $a$: $\big(f(v),\ f'(v) \cdot s\big)$.

- `+`, `-`, `*` and `/` work between two `Dual`s and between a `Dual` and a plain number, on either side. `-a` works as well. A plain number has the slope 0.
- `a ** n` works for a plain number `n`, with $f'(v) = n v^{n-1}$.
- The methods `a.exp()`, `a.log()` and `a.sin()` return a new `Dual`.

Then write `derivative(f, x)`, the slope of `f` at the number `x`.

### Example

```python
f = lambda x: x**2 * x.sin() + 3 / x
print(derivative(f, 2.0))
print(2 * 2 * math.sin(2) + 4 * math.cos(2) - 3 / 4)

def root(a):
    x = a
    for _ in range(20):
        x = (x + a / x) / 2
    return x

print(derivative(root, 9.0))
```

```text output
1.2226023611141572
1.2226023611141572
0.16666666666666666
```

The second function is a loop that finds a square root. Nobody has told it the formula $\frac{1}{2\sqrt a}$, and at 9 it gives $\frac16$.

### Rules

- `a.value` and `a.slope` give the two numbers.
- No operation changes its operands.
- `derivative` also works if `f` ignores its argument and returns a plain number. Then it is 0.

### Hints

<details>
<summary>Hint 1: plain numbers</summary>

Begin each operation by turning the other side into a `Dual` if it is none. A small helper function does that in one place.

</details>

<details>
<summary>Hint 2: a number on the left</summary>

For `3 / x`, Python first asks 3, which knows nothing of `Dual`. Then it calls `x.__rtruediv__(3)`. For `+` and `*`, the order does not matter, so `__radd__ = __add__` is enough. What about `-` and `/`?

</details>

<details>
<summary>Hint 3: which slope does x begin with?</summary>

You ask how the result changes when `x` changes by 1. So how much does `x` itself change?

</details>

## Theory

### Why it is exact

Write a number a little next to $v$ as $v + s\varepsilon$, and leave out everything with $\varepsilon^2$, because it is as good as nothing. Then

$$(v + s\varepsilon)(u + r\varepsilon) = vu + (su + vr)\,\varepsilon$$

which is the rule for the product. No difference of two nearly equal numbers is taken anywhere, and so no digits are lost. The two results of the example agree to the last digit.

### Forward and backward

This way is called *forward mode*. It follows one input through the calculation, and costs about twice as much as the calculation itself. For a function with one input and a million outputs, it gives all slopes in one go. For a network, it is the other way round: a million weights and one loss. Following each weight would take a million passes. So deep learning goes [backward](dl-core-minimal-autograd-engine), from the loss to all weights at once.

## Explanation

The chain rule never appears as such. It is hidden in "times $s$": each function multiplies by the slope that comes in.

Loops, conditions and recursion need nothing special. The numbers go through the program as usual, and the slopes go with them.

Automatic differentiation differs from both other ways. A formula that a computer algebra system produces can become huge. A difference of two points has an error, and one has to choose the distance. Here, one gets the exact slope of what the program really does at this point, and that includes its mistakes.

## Afterwards

<details>
<summary>What does a dual number carry, and what happens in a product?</summary>

Its value and its slope. In a product, the values are multiplied, and the slope follows the product rule: $s u + v r$.

</details>

<details>
<summary>Why do neural networks use the backward way and not the forward one?</summary>

The forward way follows one input per pass. A network has millions of weights and a single loss, and going backward from the loss gives all slopes in one pass.

</details>
