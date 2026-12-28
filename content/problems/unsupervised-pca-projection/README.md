---
name: unsupervised-pca-projection
title: The directions that say most (PCA)
tags: [machine-learning, pca, linear-algebra]
difficulty: Intermediate
---

## Statement

Height and arm length, measured on a hundred people, are two features and hardly two pieces of information: who is tall has long arms. In a picture the points lie along a slanted line. *Principal component analysis* turns the axes until the first one runs along this line. The second one is at a right angle to it, in the direction in which most of the rest varies, and so on. If one then keeps only the first few axes, most of what distinguishes the points is still there.

Write two functions.

`pca_fit(input, n_components)` looks at the data $(N, D)$ and returns a dict:

| key | shape | |
| --- | --- | --- |
| `"mean"` | $(D,)$ | the mean of each feature |
| `"components"` | $(C, D)$ | the first $C$ directions, one in each row, all of length 1 |
| `"explained_variance"` | $(C,)$ | the variance of the data along each of them, largest first |

`pca_transform(model, input)` returns for each row its coordinates on these axes, $(M, C)$: subtract the mean, then take the dot product with each direction.

### Example

Five points along a slanted line. The first direction goes along it. Beside the line there is hardly any variance.

```python
X = np.array([[2.0, 1.0], [4.0, 2.2], [6.0, 2.8], [8.0, 4.1], [10.0, 4.9]])
model = pca_fit(X, 2)
print(model["components"].round(2))
print(model["explained_variance"].round(3))
print(pca_transform(model, X)[:, 0].round(2))
```

```text output
[[ 0.9   0.44]
 [-0.44  0.9 ]]
[12.357  0.018]
[-4.47 -2.15 -0.09  2.28  4.43]
```

### Rules

- The variance divides by $N - 1$.
- A direction and its opposite are equally good. Choose the one in which the number with the largest absolute value is positive.
- `pca_transform` subtracts the mean that the model has learned, not that of the rows it gets.
- `n_components` is at most the smaller one of $N$ and $D$.

### Hints

<details>
<summary>Hint 1: one function does most of it</summary>

`np.linalg.svd(centered, full_matrices=False)` takes the centered data apart into three pieces. The rows of the third one are the directions, sorted already.

</details>

<details>
<summary>Hint 2: from singular values to variances</summary>

The second piece holds one number $s$ for each direction, and $s^2$ is the sum of the squared coordinates along it. What is missing to a variance?

</details>

<details>
<summary>Hint 3: the sign of each row</summary>

Find the column of the largest absolute value in each row, read the number that stands there, and multiply the row by its sign.

</details>

## Theory

### The direction with the largest variance

Take centered data $X$ and a direction $v$ of length 1. The coordinates along it are $Xv$, and their variance is $\frac{1}{N-1} \lVert Xv \rVert^2$. Which $v$ makes this largest?

The singular value decomposition writes $X = U S V^\top$. $U$ and $V$ only turn, and $S$ stretches along the axes by $s_1 \ge s_2 \ge \dots$ So $\lVert X v \rVert$ is largest if $v$ is the first row of $V^\top$: that is the direction that gets the largest stretch, $s_1$. The variance there is $\frac{s_1^2}{N-1}$. Among all directions at a right angle to it, the second row is the best one, and so on.

### Why the mean has to go

Without subtracting it, the first direction points from zero to the middle of the cloud, whatever the cloud looks like. It then says where the data are and not how they vary.

## Explanation

In books, PCA often begins with the covariance matrix $\frac{1}{N-1} X^\top X$ and its eigenvectors. They are the same directions. The way over the SVD is more exact, because forming $X^\top X$ squares all numbers and loses half of the digits.

The mean belongs to the model. If new rows are centered by their own mean, a single new row always lands on 0, wherever it is. The same mistake with a scaler or with missing values is one of the most frequent in practice: everything that was learned from the training data has to be used as it is.

PCA looks at variance only, so a feature in millimeters outweighs one in meters. If the units say nothing, bring all features to the same scale first. And the direction with the largest variance need not be the one that matters: two classes can differ in the last component and nowhere else.

`sklearn.decomposition.PCA` does the same, with the same rule for the signs.

## Afterwards

<details>
<summary>What is the first principal component?</summary>

The direction in which the centered data vary most.

</details>

<details>
<summary>What do you have to do to new rows before you project them?</summary>

Subtract the mean of the training data, the one that the model has stored. Not their own.

</details>

<details>
<summary>How do the singular values of the centered data give the variances?</summary>

Square them and divide by $N - 1$.

</details>
