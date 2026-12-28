---
name: research-double-descent-min-norm
title: Of all solutions, the shortest one
tags: [linear-algebra, optimization, generalization]
difficulty: Advanced
---

## Statement

Three equations with five unknowns have infinitely many solutions. A network with more weights than examples is in the same position: infinitely many weights fit the data exactly. Which of them does the training find? For a linear model, the answer is known, and it is beautiful. Gradient descent that starts at 0 finds the *shortest* solution, although nobody has asked for it.

$X$ is $(n, d)$ with fewer examples than features, $n < d$, and its rows are independent. A solution is a $w$ with $Xw = y$.

- `shortest(X, y)` returns the solution with the smallest $\lVert w \rVert$:

$$w^* = X^\top (X X^\top)^{-1} y$$

- `descend(X, y, start, lr, steps)` goes `steps` steps of gradient descent on $\frac12 \lVert Xw - y \rVert^2$ from the weights `start`, and returns the weights at the end.
- `where_it_ends(X, y, start)` says without any step where a long descent from `start` arrives: at the solution that is *closest to the start*. Return it.

### Example

Two equations for four unknowns. From 0, the descent finds the shortest solution. From another start, it finds another one.

```python
X, y = np.array([[1.0, 2.0, 0.0, 1.0], [0.0, 1.0, 1.0, -1.0]]), np.array([4.0, 1.0])
print(shortest(X, y).round(3), np.linalg.norm(shortest(X, y)).round(3))
for start in (np.zeros(4), np.array([5.0, 0.0, 0.0, 0.0])):
    w = descend(X, y, start, lr=0.1, steps=500)
    print(w.round(3), (X @ w).round(3), where_it_ends(X, y, start).round(3))
```

```text output
[0.647 1.412 0.118 0.529] 1.645
[0.647 1.412 0.118 0.529] [4. 1.] [0.647 1.412 0.118 0.529]
[ 4.765 -0.059  0.412 -0.647] [4. 1.] [ 4.765 -0.059  0.412 -0.647]
```

### Rules

- `shortest` solves a system of equations with an $(n, n)$ matrix. A test has 20 examples with 200,000 features, where a matrix $(d, d)$ would not fit into memory.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a sum of rows</summary>

The gradient is $X^\top (Xw - y)$. Every step adds some mix of the rows of $X$ to the weights. If one starts at 0, what kind of vector can $w$ ever be?

</details>

<details>
<summary>Hint 2: no inverse</summary>

`np.linalg.solve(A, b)` computes $A^{-1} b$ without the inverse. It is faster and more accurate.

</details>

<details>
<summary>Hint 3: move the start to 0</summary>

Write $w = \text{start} + v$. Which equation does $v$ have to solve? And where does $v$ begin?

</details>

## Theory

### Why it is the shortest

Every solution can be split into two parts: one that is a mix of the rows of $X$, and one, $z$, that is perpendicular to all rows. The second part does nothing: $Xz = 0$. So all solutions have the *same* first part and differ in $z$. The parts are perpendicular, so

$$\lVert w \rVert^2 = \lVert \text{first part} \rVert^2 + \lVert z \rVert^2$$

and the shortest one is that with $z = 0$. A mix of rows can be written as $X^\top c$. Put it into $Xw = y$, and out comes the formula above.

### Why gradient descent finds it

Every gradient is a mix of rows. Starting at 0, the weights are always a mix of rows too, and they never get a part $z$. When the error is 0, there is only one solution of this kind. From another start, its part $z$ stays untouched for the whole descent. That is why one ends at the closest solution.

## Explanation

This is an *implicit* preference: it stands in no loss, and it comes from the method and the start. It is one of the reasons why models with [far more weights than examples](dl-training-overparameterization-double-descent) can be good on new data. Small weights make a calm function.

For [Adam](dl-training-adam-full-update), it is not true. Its steps are divided number by number, so they are no longer mixes of rows, and it ends at another solution. Which one is better depends on the task.

`np.linalg.pinv(X) @ y` and `np.linalg.lstsq` return the same shortest solution. They also work if rows depend on each other.

## Afterwards

<details>
<summary>Which solution does gradient descent find if a linear model has more weights than examples?</summary>

The one closest to where it began. From 0, that is the shortest of all.

</details>

<details>
<summary>Why can gradient descent never add something that is perpendicular to all examples?</summary>

Every gradient is a mix of the examples. So the part of the weights that is perpendicular to them stays as it was at the start.

</details>
