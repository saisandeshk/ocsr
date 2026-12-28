---
name: research-ntk-linear-kernel
title: Train a model without its weights
tags: [kernels, gradient-descent, linear-algebra]
difficulty: Advanced
---

## Statement

A linear model for texts has one weight for each word, perhaps a million. You have twenty texts. Must one really move a million numbers to learn from twenty examples? No. It is enough to know how *similar* the texts are to each other.

Let $f = Xw$ be the answers of the model, with $X$ of shape $(N, D)$, starting from $w = 0$. Gradient descent on $\frac{1}{2} \sum_i (f_i - y_i)^2$ takes the steps

$$w \leftarrow w - \eta\, X^\top (X w - y)$$

Every step adds a mix of the rows of $X$ to the weights. So at any time $w = X^\top a$ for some $a$ with only $N$ numbers. Then the answers are $f = X X^\top a = K a$, where $K$ is the table of all dot products of the rows, the *kernel*.

Write two functions.

`linear_kernel(X1, X2)` returns the dot products of all rows of `X1`, $(M, D)$, with all rows of `X2`, $(N, D)$. The shape is $(M, N)$.

`train(K, y, K_new, rate, steps)` returns the answers for $M$ new examples after this many steps. `K` is the kernel of the training examples among themselves, $(N, N)$, `y` is $(N,)$, and `K_new` is the kernel of the new examples with the training examples, $(M, N)$. The weights never appear.

### Example

First the same training twice, with 5000 weights and with 20 numbers. Then a task that no linear model can solve: the answer is 1 if both inputs are equal, and $-1$ otherwise. With another measure of similarity, $(1 + x \cdot x')^2$, the same function learns it.

```python
rng = np.random.default_rng(0)
X, y = rng.normal(size=(20, 5000)), rng.normal(size=20)
X_new = X[:3] + rng.normal(size=(3, 5000))
w = np.zeros(5000)
for _ in range(100):
    w -= 1e-4 * X.T @ (X @ w - y)
print((X_new @ w).round(4))
K, K_new = linear_kernel(X, X), linear_kernel(X_new, X)
print(train(K, y, K_new, 1e-4, 100).round(4))

X = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 1.0], [-1.0, -1.0]])
y = np.array([1.0, -1.0, -1.0, 1.0])
K = linear_kernel(X, X)
print(train(K, y, K, 0.05, 200).round(2))
print(train((1 + K) ** 2, y, (1 + K) ** 2, 0.05, 200).round(2))
```

```text output
[ 1.2078 -0.2163 -0.2575]
[ 1.2078 -0.2163 -0.2575]
[0. 0. 0. 0.]
[ 1. -1. -1.  1.]
```

### Rules

- The training begins with $w = 0$. After 0 steps, all answers are 0.
- `train` must work for any kernel, not only for that of dot products.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the step for a</summary>

Put $w = X^\top a$ into the step above. On both sides there is $X^\top$ times something. What does $a$ become?

</details>

<details>
<summary>Hint 2: a new example</summary>

Its answer is $x \cdot w = x \cdot X^\top a$. Which numbers of `K_new` are in there?

</details>

## Theory

### The weights drop out

Start with $w = 0$, so $a = 0$. If $w = X^\top a$ before a step, then afterwards

$$w = X^\top a - \eta\, X^\top (X X^\top a - y) = X^\top \big( a - \eta\, (K a - y) \big)$$

So $w$ keeps this form, and the step for $a$ is

$$a \leftarrow a - \eta\, (K a - y)$$

The number $D$ does not occur any more. One step costs $N^2$, however many weights there are.

### What one example does to another

Take one step with a single training example $j$, whose answer is off by $e$. It moves the answer to example $i$ by $-\eta\, e\, K_{ij}$. So the kernel says how much learning one thing changes the answer to another. If $K_{ij} = 0$, they do not touch each other.

## Explanation

Since only dot products occur, one may replace them. $(1 + x \cdot x')^2$ is the dot product of two longer rows, which hold all inputs, their squares and their products. These rows are never written down. For other kernels, like $e^{-\lVert x - x' \rVert^2}$, they would even be infinitely long. This is the *kernel trick*.

It also tells something about networks. If a network is very wide, a small step hardly changes any single weight, and the answers depend on the weights nearly in a straight line. Then the same calculation holds, with the dot products of the *gradients* of two examples as the kernel. It is called the *neural tangent kernel*. In that limit, training a network is the few lines above.

Real networks are not that wide. Their gradients change during training, and that is how they learn features of their own. A kernel stays as it is.

The price is in $N$. With a million examples, $K$ has $10^{12}$ entries, and the way over the weights is the cheaper one.

## Afterwards

<details>
<summary>Why can one train a linear model without computing its weights?</summary>

Starting from 0, the weights are always a mix of the training rows. All answers can be written with the dot products between examples.

</details>

<details>
<summary>What does the entry $K_{ij}$ of the kernel tell about learning?</summary>

How much a step on example $j$ changes the answer to example $i$.

</details>

<details>
<summary>What is the kernel trick?</summary>

Replacing the dot product by another similarity. It is the dot product of longer rows that one never has to write down.

</details>
