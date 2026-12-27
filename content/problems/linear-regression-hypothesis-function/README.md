---
name: linear-regression-hypothesis-function
title: A line with many inputs
tags: [machine-learning, linear-regression, matrices]
difficulty: Beginner
---

## Statement

The price of a flat grows with its area and with the number of rooms. A linear model says by how much: it multiplies each feature by a weight, adds everything up, and adds a constant on top, the bias. One matrix product does this for many flats at once, and also for several things to be predicted, such as the price and the heating costs.

Write `linear(input, weight, bias=None)`.

| | shape | |
| --- | --- | --- |
| `input` | $(N, D)$ | one row for each of $N$ examples, one column for each of $D$ features |
| `weight` | $(K, D)$ | one row for each of $K$ outputs |
| `bias` | $(K,)$ | one constant for each output, or `None` |
| result | $(N, K)$ | |

The output $k$ for the example $n$ is

$$\hat{y}_{nk} = \sum_{d} x_{nd}\, w_{kd} + b_k$$

### Example

Two flats with 100 and 60 square meters and with 4 and 2 rooms. The first output is the price, the second one the heating costs.

```python
flats = np.array([[100.0, 4.0], [60.0, 2.0]])
weight = np.array([[3.0, 10.0], [0.5, 2.0]])
print(linear(flats, weight, np.array([20.0, 5.0])))
```

```text output
[[360.  63.]
 [220.  39.]]
```

### Rules

- The result always has two axes. With one example or one output it is $(1, K)$ or $(N, 1)$.
- Without a bias, nothing is added.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which way round</summary>

A matrix product needs equal lengths in the middle. `input` ends with $D$, and `weight` also ends with $D$. What has to happen to one of them?

</details>

<details>
<summary>Hint 2: the bias</summary>

The product has the shape $(N, K)$, and the bias $(K,)$. NumPy lines shapes up from the right. To which axis does the bias belong?

</details>

## Theory

### Why the weights stand in rows

Row $k$ of the weights holds everything that output $k$ needs: one number per feature. This is the order in which PyTorch keeps them in `nn.Linear`, and so the product needs $W$ transposed: $\hat{Y} = X W^\top + b$. In books one often finds $W x$ for a single example $x$ that stands as a column. It is the same calculation: with many examples in rows, both sides are turned over.

## Explanation

If $K = D$, the weight matrix is square, and `input @ weight` without the transposition runs without an error. Every number is then wrong. Tests with a square matrix that is symmetric would not even notice. This is why it pays to check shapes with lengths that all differ.

The bias is added to every row by broadcasting. If $N = K$, a bias on the wrong axis also fits. It then adds the same constant to all outputs of an example.

In PyTorch the function is called `torch.nn.functional.linear` and takes its arguments in this order.

## Afterwards

<details>
<summary>What are the shapes in $\hat{Y} = X W^\top + b$ for N examples, D features and K outputs?</summary>

$X$ is $(N, D)$, $W$ is $(K, D)$ and turned over to $(D, K)$, $b$ is $(K,)$, and the result is $(N, K)$.

</details>

<details>
<summary>When does a forgotten transposition go unnoticed?</summary>

When the matrix is square: the shapes fit, and only the numbers are wrong. So test with lengths that differ.

</details>
