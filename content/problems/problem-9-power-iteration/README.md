---
name: problem-9-power-iteration
title: Which page is the most important?
tags: [math, linear-algebra, eigenvalues]
difficulty: Intermediate
---

## Statement

A page is important if important pages link to it. That sounds like a circle, and it is an equation: with a matrix $A$ that says who links to whom, the vector $v$ of importance satisfies $A v = \lambda v$ with the largest $\lambda$. A search engine has billions of pages, and no formula helps there. What does help is to start anywhere and multiply:

$$v \leftarrow \frac{A v}{\lVert A v \rVert}$$

Again and again, this *power iteration* turns every start into the direction that $A$ stretches most.

Write `power_iteration(A, v, tolerance=1e-10, limit=10_000)`. `A` is $(N, N)$ and `v` the start, $(N,)$. Repeat the step above until it changes no entry of $v$ by more than `tolerance`, or until `limit` steps are done. Return the triple `(value, v, steps)`: the eigenvalue as a `float`, the vector of length 1, and how many steps were taken.

With a $v$ of length 1, the eigenvalue is $\lambda = v \cdot A v$.

### Example

Four pages. All others link to page 0, and nobody links to page 3. Page 1 has a single link, but it comes from page 0, so it is nearly as important.

```python
# Column j shares the vote of page j among the pages that it links to.
A = np.array([[0, 1, 1, 1 / 2], [1, 0, 0, 0], [0, 0, 0, 1 / 2], [0, 0, 0, 0]])
A = 0.85 * A + 0.15 / 4
value, v, steps = power_iteration(A, np.ones(4))
print(round(value, 6), (v / v.sum()).round(3))
```

```text output
1.0 [0.471 0.438 0.053 0.038]
```

### Rules

- The start is not 0 and may have any length. The first step is counted from the start scaled to length 1.
- The step after which the change is small enough is counted, and its result is the one that is returned.
- In all tests, the largest eigenvalue is positive, and all others are smaller in absolute value. The start is never without a part along the vector that is looked for.
- The vector keeps the sign that comes out. `A` and `v` are not changed.

### Hints

<details>
<summary>Hint 1: what to compare</summary>

You need the vector before and after a step at the same time. When do you overwrite the old one?

</details>

<details>
<summary>Hint 2: why the length matters</summary>

Try it without dividing, with a matrix whose largest eigenvalue is 10. What is in $v$ after 400 steps?

</details>

## Theory

### Why it works from any start

Think of the start as a mix of the eigenvectors, $v = \alpha_1 v_1 + \alpha_2 v_2 + \dots$ After $n$ steps, apart from the scaling, it is

$$A^n v = \lambda_1^n \Big( \alpha_1 v_1 + \alpha_2 \big(\tfrac{\lambda_2}{\lambda_1}\big)^n v_2 + \dots \Big)$$

Every quotient in the brackets is smaller than 1, so its power goes to 0. Only $v_1$ is left.

### How long it takes

The error shrinks by $\frac{|\lambda_2|}{\lambda_1}$ with each step. With 0.5, ten digits take 33 steps. With 0.99, they take more than 2,000. If both are equally large, it never ends, and for this case there is the limit.

## Explanation

Each step needs one product with $A$ and nothing else of it. The matrix of the web has billions of rows and a few entries in each, so the product is cheap, while any method that changes the matrix would fill it up.

The 0.85 in the example is the other half of the idea. Somebody who follows links ends in a dead end, or goes in circles. So with a chance of 15%, they jump to any page. This makes $\frac{|\lambda_2|}{\lambda_1}$ at most 0.85, and the method is done after about a hundred steps, however large the web is.

If the largest eigenvalue is negative, the vector turns over at each step, and comparing it with the last one never gives a small change. If the start has no part along $v_1$ at all, only rounding errors bring it in. A random start avoids this.

The same loop finds the largest [singular value](math-svd) of a layer. For this, one multiplies in turn with the matrix and its transpose. Some networks divide by it at every training step to keep a layer from stretching too much, and a single step each time is enough, because the weights change slowly.

## Afterwards

<details>
<summary>What does power iteration do, and what does it find?</summary>

It multiplies a vector by the matrix again and again and scales it to length 1. What remains is the eigenvector with the largest eigenvalue in absolute value.

</details>

<details>
<summary>What decides how many steps it needs?</summary>

The quotient of the second largest and the largest eigenvalue. The error shrinks by this factor in each step.

</details>

<details>
<summary>Why is it the method of choice for a matrix with billions of rows?</summary>

It only needs products with the matrix. Those are cheap if nearly all entries are 0.

</details>
