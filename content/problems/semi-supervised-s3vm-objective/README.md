---
name: semi-supervised-s3vm-objective
title: Draw the border where nobody lives (semi-supervised SVM)
tags: [semi-supervised, svm, optimization]
difficulty: Advanced
---

## Statement

Two labels, and two hundred points without one. A support vector machine that sees only the two labels puts its [street](support-vector-machines-margin-maximization) halfway between them, and perhaps right through a heap of the others. That cannot be a border between two classes. A *semi-supervised* machine wants the street to be empty of *all* points. With $f(x) = w \cdot x + b$, it minimizes

$$\frac{1}{2} \lVert w \rVert^2 + C \sum_{\text{labeled}} \max(0,\, 1 - y_i f(x_i)) + C_u \sum_{\text{unlabeled}} \max(0,\, 1 - \lvert f(x_j) \rvert)$$

A point without a label may lie on either side, but not in the street.

- `s3vm_objective(w, b, X_l, y_l, X_u, C, C_u)` returns this value as a `float`. `X_l` is $(L, D)$, `y_l` is $(L,)$ with $-1$ and $1$, `X_u` is $(U, D)$, and `w` is $(D,)$.
- `best_line(lines, X_l, y_l, X_u, C, C_u, balance=None)` returns the number of the best of many lines, as an `int`. `lines` is a list of pairs `(w, b)`. If `balance` is a number, only those lines may win for which the share of the unlabeled points with $f(x) > 0$ differs from the share of the labels that are $1$ by at most `balance`.

`many_lines` in the starter makes lines in all directions, with several distances from 0 and several street widths.

### Example

Two long heaps side by side. Each has one label, one at its lower and one at its upper end, so the connection is slanted.

```python
rng = np.random.default_rng(0)
truth = np.arange(200) % 2 * 2 - 1
X_u = rng.normal(size=(200, 2)) * [0.8, 3] + 2 * truth[:, None] * [1, 0]
X_l, y_l = np.array([[-2.0, -4.0], [2.0, 4.0]]), np.array([-1, 1])
lines = many_lines()
for C_u, balance in ((0.0, None), (1.0, None), (1.0, 0.1)):
    w, b = lines[best_line(lines, X_l, y_l, X_u, 1.0, C_u, balance)]
    side = np.sign(X_u @ w + b)
    correct, positive = (side == truth).mean(), (side > 0).mean()
    print(C_u, balance, "correct", correct, "positive", positive)
```

```text output
0.0 None correct 0.775 positive 0.485
1.0 None correct 0.5 positive 1.0
1.0 0.1 correct 0.995 positive 0.495
```

### Rules

- Of several equally good lines, the first one wins. A later one only wins if its value is smaller by more than `1e-12`.
- `X_u` can be empty, with the shape $(0, D)$. Its term is 0 then, and with a `balance` its share of points on the positive side counts as 0.
- If no line fulfills the condition of `balance`, raise a `ValueError`.
- Labels other than $-1$ and $1$ raise a `ValueError`. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a point without a label</summary>

$\lvert f \rvert$ is what $y f$ would be if the point had the label that the machine gives it.

</details>

<details>
<summary>Hint 2: first the condition, then the value</summary>

Go through the lines with `enumerate`, skip those that are out of balance, and remember the best so far. What is the best value at the start?

</details>

## Theory

### A hat instead of a valley

The ordinary hinge loss of a labeled point has a single valley, and so has its sum. The loss of an unlabeled point looks like a hat: 1 at the border, and falling to both sides. A sum of hats has many valleys, one for each way of dividing the points. No method that goes downhill step by step finds the best one with certainty. That is why this page tries lines and does not descend.

### Why the balance is needed

There is a cheap way to have no unlabeled point in the street: move the street away from all points. Then everybody is on the same side, and only a labeled point or two pay. With two labels and two hundred other points, that is the cheapest solution of all. The condition forbids it: about as many points on each side as among the labels.

## Explanation

The three lines of the example are three stages. With the labels alone, the street is slanted and cuts through both heaps. With the unlabeled points and no balance, all of them end on one side. With both, the border is upright and stands in the gap.

The assumption behind it is that classes are separated by a region with few points. As with [EM with labels](semi-supervised-e-step), it can be wrong. If the border between the classes runs through a heap, the machine looks for a gap elsewhere, and is sure of it.

The older name is *transductive* support vector machine, since the original aim was to label exactly the points that are there, and no others. Real programs start with the ordinary machine, give preliminary labels, raise $C_u$ slowly, and exchange two labels at a time when that lowers the value.

Networks use the same idea under the name of *entropy minimization*: an extra loss for unlabeled rows that is small if the network is sure, whichever class it is sure of. The danger is the same as well. Without a brake, the network says the same class to everybody, and is very sure.

## Afterwards

<details>
<summary>What does a semi-supervised support vector machine want from points without labels?</summary>

That they do not lie in the street. On which side they lie does not matter.

</details>

<details>
<summary>What happens without a condition on the balance?</summary>

The street is moved to where there are no points at all, and everybody is on the same side.

</details>

<details>
<summary>Why is this problem hard to solve, unlike that of the ordinary machine?</summary>

The loss of an unlabeled point has two valleys, one on each side. The sum has a great many.

</details>
