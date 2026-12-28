---
name: problem-55-linear-svm-hinge-loss
title: Right is not enough (the margin)
tags: [classification, svm, loss]
difficulty: Beginner
---

## Statement

Many lines can separate two classes. Most of them pass close to some example, and the next example of that kind falls on the wrong side. A support vector machine looks for the line with the widest empty street around it.

```text
      -   -        ╱    ╱    ╱      +
         -        ╱    ╱    ╱    +
     -     (-)   ╱    ╱   (+)       +
             margin 0 is the middle,
             ±1 are the edges of the street
```

The classes are written as $y_i = -1$ and $+1$. The number that everything depends on is the margin of an example:

$$m_i = y_i\,(w \cdot x_i + b)$$

It is positive if the example is on the right side, and at least 1 if it is not in the street. Only examples below 1 cost something:

$$L = \frac{\lambda}{2} \lVert w \rVert^2 + \frac{1}{N} \sum_i \max(0,\; 1 - m_i)$$

The first term makes the street wide: it is $2 / \lVert w \rVert$ across.

- `svm_objective(X, y, w, b, reg)` returns $L$ as a `float`, with `reg` for $\lambda$. `X` is `(N, d)`, `y` is `(N,)`, `w` is `(d,)`, and `b` is a number.
- `support(X, y, w, b)` returns the row numbers of the examples that hold the street in place: those with a margin of 1 or less, allowing `1e-9` for rounding, in ascending order.

### Example

Four points on a line, and the border at 0. The first is far away. The second stands on the edge of the street. The third is inside it: on the right side, and yet it costs 0.5. The last one is on the wrong side and costs 2.

```python
X = np.array([[3.0], [1.0], [0.5], [1.0]])
y = np.array([1, 1, 1, -1])
w, b = np.array([1.0]), 0.0
print(svm_objective(X, y, w, b, reg=0.0))
print(svm_objective(X, y, w, b, reg=0.1))
print(support(X, y, w, b))
```

```text output
0.625
0.675
[1 2 3]
```

### Rules

- $b$ is not part of the penalty.
- If `y` holds anything else than -1 and 1, raise a `ValueError`. This is for people who bring labels 0 and 1.

### Hints

<details>
<summary>Hint 1: one array of margins</summary>

Both functions need the margin of every example. Which shape has it, and which product gives it for all rows at once?

</details>

<details>
<summary>Hint 2: never below 0</summary>

An example with the margin 7 must not make up for one with the margin -5. Where does the maximum have to stand, inside the mean or outside?

</details>

## Explanation

`np.maximum(0, 1 - m)` compares number by number. `np.max` would return the largest single one.

The labels 0 and 1 are the usual accident. With $y = 0$, every margin is 0 and every loss 1, whatever the model says. Nothing crashes, and half of the examples have no influence. That is why the check is worth its line.

Examples with a margin above 1 cost nothing, and moving or removing them changes nothing. The solution is held by the few that stand on the edge, inside the street, or on the wrong side. They are called support vectors and gave the method its name. In logistic regression, every example pulls a little, even one that is far away on the right side.

Making $w$ twice as long doubles all margins without moving the border. So one could satisfy all margins with a long $w$. The penalty works against this, and that is how "wide street" gets into the formula: the shorter $w$ is, the farther apart are the lines where the score is $+1$ and $-1$.

scikit-learn's `SVC` writes the same goal with a factor `C` in front of the sum of the losses in place of $\lambda$ in front of the length. A large `C` is a small `reg`.

## Afterwards

<details>
<summary>What is the margin of an example, and when does it cost something in an SVM?</summary>

The label (−1 or +1) times the score. It costs something below 1, so also on the right side if it is too close.

</details>

<details>
<summary>What are support vectors?</summary>

The examples on the edge of the street, inside it, or on the wrong side. All others could be removed without changing the solution.

</details>

<details>
<summary>What happens if an SVM gets the labels 0 and 1?</summary>

Every example with label 0 has the margin 0 and the loss 1, whatever the model does. It has no influence, and no error is raised.

</details>
