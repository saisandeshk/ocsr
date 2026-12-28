---
name: problem-66-polynomial-features
title: Products that let a flat model bend
tags: [math, features, polynomials]
difficulty: Intermediate
---

## Statement

A lamp has two switches, and it burns if exactly one of them is on. No weights for the two switches can say this: $w_1 x_1 + w_2 x_2$ treats each switch on its own. Add the *product* $x_1 x_2$ as a third feature, and it works. The model stays linear in its weights, only the table gets more columns.

In general, one takes all products of the $D$ features with up to a given number of factors, where a factor may repeat. For two features $x_0, x_1$ and degree 2, these are

$$1, \quad x_0,\ x_1, \quad x_0^2,\ x_0 x_1,\ x_1^2$$

Write two functions.

`products(D, degree)` returns the list of all products, each as a tuple with the numbers of its factors in increasing order. `()` stands for the 1, `(0, 1)` for $x_0 x_1$ and `(1, 1)` for $x_1^2$.

`expand(X, degree)` takes a table $(N, D)$ and returns the table with one column for each product, $(N, K)$, in the order of the list.

### Example

The four positions of two switches. With the product, a sum of columns gives the lamp.

```python
print(products(2, 2))
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
table = expand(X, 2)
print(table)
print(table @ np.array([0, 1, 1, 0, -2, 0]))
```

```text output
[(), (0,), (1,), (0, 0), (0, 1), (1, 1)]
[[1 0 0 0 0 0]
 [1 0 1 0 0 1]
 [1 1 0 1 0 0]
 [1 1 1 1 1 1]]
[0 1 1 0]
```

### Rules

- Products with fewer factors come first. Among those with the same number, the order is that of the tuples: `(0, 0)`, `(0, 1)`, `(0, 2)`, `(1, 1)`, …
- Each product occurs once. `(1, 0)` is the same as `(0, 1)` and is not in the list.
- `degree` is a whole number from 0 on. For 0, only the 1 is left.
- `itertools` is allowed.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: the list</summary>

Which function in `itertools` chooses with repetition and without regard to the order?

</details>

<details>
<summary>Hint 2: one column</summary>

With the tuple `(0, 0, 2)`, what does `X[:, [0, 0, 2]]` give you? And what is still missing? Does it also work for the empty tuple?

</details>

## Theory

### How many columns there are

Write a product of degree at most $d$ as a row of $d$ stars, divided into $D + 1$ groups by $D$ bars. The first group holds the unused factors, the others say how often each feature occurs. For $d = 3$ and two features, `*|**|` is $x_0^2$. Each product is one such row, and there are $d + D$ places for the $D$ bars:

$$K = \binom{D + d}{D}$$

With 2 features and degree 2 this is 6. With 100 features, it is 5151 for degree 2 and 176,851 for degree 3. So one cannot go far this way.

## Explanation

Two features and a degree of 2 already give circles, ellipses and hyperbolas as borders between classes, since these are the curves that a quadratic equation describes. The weights are found as before, for example with [the normal equation](problem-46-linear-regression-normal-equation).

Three things go wrong in practice. Powers of large numbers are enormous: a feature around 1000 becomes a billion in the third power. So one [scales the features](math-feature-scaling) first. Neighboring powers are nearly mixtures of each other, which makes the equations sensitive. And with many columns the model fits the noise, which [the next problem](evaluation-bias-variance-tradeoff) measures.

A support vector machine with a polynomial kernel uses all these columns without ever building them. A neural network finds its own products and bends, instead of taking all that exist.

scikit-learn has the class `PolynomialFeatures`, with the same order of columns.

## Afterwards

<details>
<summary>Why can no linear model of two switches describe "exactly one is on"?</summary>

Both on would have to give the sum of what each one gives alone. It gives 0 instead of 2. The product of the two repairs this.

</details>

<details>
<summary>Is a model with the features $x$, $x^2$ and $x^3$ linear?</summary>

In its weights, yes. As a function of $x$, no.

</details>

<details>
<summary>How many products of up to $d$ factors do $D$ features have?</summary>

$\binom{D + d}{D}$. With 100 features and degree 3 that is more than 170,000.

</details>
