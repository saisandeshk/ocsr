---
name: dl-activation-softplus
title: Softplus that keeps its small numbers
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

Softplus is a ReLU with a rounded corner. Its output is always positive, so networks use it where a number has to be: for a standard deviation or a rate. It also hides in every classification loss. Its formula breaks at both ends when you type it in as it stands.

`softplus(x, beta=1.0)` returns, element by element,

$$y = \frac{1}{\beta} \log\!\left( 1 + e^{\beta x} \right)$$

A larger $\beta$ makes the corner sharper.

```text
 x        1 + exp(x)     log of it    should be
 1000     inf            inf          1000
 -40      1.0            0.0          4.2e-18
```

Find a form that is right for both rows, and use it for all inputs.

### Example

The first number is tiny and still there. The last one is `x` itself.

```python
print(softplus(np.array([-40.0, 0.0, 1000.0])))
print(softplus(np.array([-1.0, 0.0, 1.0]), beta=4).round(4))
```

```text output
[4.24835426e-18 6.93147181e-01 1.00000000e+03]
[0.0045 0.1733 1.0045]
```

### Rules

- `x` may have any shape, and `beta` is positive.
- Every result is right to nine digits, the tiny ones as well.
- Nothing overflows on the way. The tests turn such a warning into an error.
- `np.logaddexp` does the whole work, so leave it out.

### Hints

<details>
<summary>Hint 1: the lower row</summary>

$1 + e^{-40}$ rounds to 1, and the digits are gone before the logarithm begins. Which function of NumPy takes $u$ and returns $\log(1 + u)$?

</details>

<details>
<summary>Hint 2: the upper row</summary>

Take $e^{z}$ out of the sum: $1 + e^{z} = e^{z} (1 + e^{-z})$. What does the logarithm make of this product, and which exponential is left?

</details>

<details>
<summary>Hint 3: one formula for both</summary>

For $z > 0$ you have $z + \log(1 + e^{-z})$, and for $z \le 0$ you have $0 + \log(1 + e^{z})$. The exponent is $-|z|$ both times. How do you write "$z$ or 0" for all elements at once?

</details>

## Theory

### Where softplus hides

For a yes-or-no question a network returns a score $x$, and the probability of "yes" is $\sigma(x)$. If "yes" is right, the loss is

$$-\log \sigma(x) = -\log \frac{1}{1 + e^{-x}} = \log(1 + e^{-x}) = \operatorname{softplus}(-x)$$

Take a score of $-1000$, which is badly wrong. Going through the probability gives $\sigma(-1000) = 0$ in the computer, and the loss is $\log 0$. Softplus gives 1000, and a gradient that says what to do. This is why losses take the scores, and why PyTorch's version is called `binary_cross_entropy_with_logits`.

## Explanation

With $z = \beta x$ the formula is

$$\log(1 + e^{z}) = \max(z, 0) + \log(1 + e^{-|z|})$$

The exponent is never positive, so nothing overflows, and `np.log1p` keeps the digits of a tiny exponential. Both ends are solved by algebra, without a threshold at which one formula takes over from another.

PyTorch's `softplus` uses a threshold: from $\beta x = 20$ on it returns `x` itself. It leaves out $e^{-20} \approx 2 \cdot 10^{-9}$ there, which `float32` could not show anyway.

The slope of softplus is $\sigma(\beta x)$. So the sigmoid is to softplus what the step from 0 to 1 is to ReLU.

## Afterwards

<details>
<summary>How do you compute $\log(1 + e^{x})$ for large $x$?</summary>

Take $e^{x}$ out: $x + \log(1 + e^{-x})$. The exponential that is left is at most 1.

</details>

<details>
<summary>Why `np.log1p(u)` and not `np.log(1 + u)`?</summary>

For a tiny $u$, `1 + u` rounds to 1 and the logarithm is 0. `log1p` never forms that sum, and returns about $u$.

</details>

<details>
<summary>Why does a loss take the scores and not the probabilities?</summary>

A probability can round to 0, and its logarithm is minus infinity. From the score the loss is $\operatorname{softplus}(-x)$, which stays finite and has a useful gradient.

</details>
