---
name: problem-56-svm-subgradient-step
title: Downhill on a function with corners
tags: [classification, svm, optimization, gradient]
difficulty: Intermediate
---

## Statement

The [loss of a support vector machine](problem-55-linear-svm-hinge-loss) has corners. An example with the margin $m_i = y_i\,(w \cdot x_i + b)$ costs $1 - m_i$ below 1 and nothing above, and exactly at 1 there is no slope. Gradient descent still works, with one precaution.

Away from the corners, the gradient of $L = \frac{\lambda}{2} \lVert w \rVert^2 + \frac{1}{N}\sum_i \max(0, 1 - m_i)$ is

$$g_w = \lambda w - \frac{1}{N} \sum_{m_i < 1} y_i\, x_i \qquad\qquad g_b = -\frac{1}{N} \sum_{m_i < 1} y_i$$

An example in a corner may be counted or left out. Here it is left out. This is called a subgradient.

- `svm_subgradient(X, y, w, b, reg)` returns the pair $(g_w, g_b)$, an array `(d,)` and a `float`.
- `train_svm(X, y, reg, lr, steps)` starts at $w = 0$, $b = 0$ and makes `steps` steps with the learning rate `lr`. It returns the pair `(w, b)` with the smallest $L$ of all that it came across, start and end included.

The precaution is the last sentence. On a function with corners, a step can lead uphill even close to the end, and the last point need not be the best.

`svm_objective(X, y, w, b, reg)` returns $L$ and is there for you.

### Example

Two groups on a line, with their closest members at -1 and 1. The street reaches exactly from one to the other, so $w = 1$. The points farther away play no role.

```python
X = np.array([[-4.0], [-1.0], [1.0], [6.0]])
y = np.array([-1, -1, 1, 1])
print(svm_subgradient(X, y, np.array([0.0]), 0.0, reg=0.01))
w, b = train_svm(X, y, reg=0.01, lr=0.01, steps=500)
print(w.round(2), round(b, 2))
```

```text output
(array([-3.]), 0.0)
[1.] 0.0
```

### Rules

- `X` is `(N, d)`, and `y` is `(N,)` with the values -1 and 1. $b$ has no penalty.
- If several points have the same smallest $L$, the first of them is returned.
- `b` is returned as a `float`. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: who pulls</summary>

A truth value per example says whether its margin is below 1. How do you sum only over those rows, without a loop?

</details>

<details>
<summary>Hint 2: by what to divide</summary>

The loss is a mean over all examples. Does the number of those that pull belong into the formula?

</details>

<details>
<summary>Hint 3: remember the best</summary>

You need three things besides the current point: the best `w`, the best `b`, and their loss. How often do you have to compare, for `steps` steps?

</details>

## Theory

### Why a step can go uphill

Take $f(x) = |x|$ and stand at 0.01. The slope is 1, and a step with a learning rate of 0.1 leads to -0.09, which is worse. A smooth function has a small slope near its minimum, so the steps get shorter by themselves. A function with a corner keeps its slope up to the end, and the steps jump back and forth across the corner.

With a fixed learning rate, one comes only as close as one step is long. If the learning rate shrinks like $1/t$, the steps end at the minimum. What is true for every subgradient: it points to a side on which the minimum does not lie. A short enough step brings you closer to the minimum, even when the loss goes up.

## Explanation

`y * (margins < 1)` holds the label of every example that pulls, and 0 for all others. One product with `X` gives the sum. The division is by all $N$, since the loss is a mean over all: if fewer examples are wrong, the pull gets weaker.

The update is an SVM in one sentence: every example that is too close pulls the border away from itself, and the penalty shortens $w$ all the time. Examples outside of the street do nothing, which makes the steps cheap.

`train_svm` compares after each step and also at the start. Leaving out the comparison returns the point where the jumping happened to stop.

The same method with one random example per step and the learning rate $1/(\lambda t)$ is known as Pegasos. ReLU networks have corners as well, and their training programs also pick one of the slopes there, 0 in most cases. Nobody notices, because hitting a corner exactly is rare.

## Afterwards

<details>
<summary>Why does the last point of a training with corners in the loss not have to be the best?</summary>

The slope does not get smaller near the minimum. The steps jump across the corner and back, and some of them go uphill.

</details>

<details>
<summary>Which examples pull at the border of an SVM in training?</summary>

Only those with a margin below 1. Each pulls the border away from itself.

</details>
