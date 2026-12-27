---
name: research-multihead-split
title: "Many small matrices are one large one"
tags: [transformers, attention]
difficulty: Intermediate
---

## Statement

The paper on the transformer describes multi-head attention with a small matrix of its own for every head: head $i$ looks at $X W_i$. Every program does it with one large matrix, multiplies once, and cuts the result. Both are the same computation, if the small matrices stand in the large one in the right way. You need this when you load a model in which they are stored one by one.

**The cut.** `split_heads(x, h)` takes one text `x` of shape `(T, d)` and returns `(h, T, d / h)`. Head $i$ gets the $i$-th group of `d / h` neighboring numbers of every position.

**The large matrix.** `join_projections(parts)` takes a list of `h` matrices $W_0, W_1, \dots$, each `(d, d / h)`, and returns one matrix $W$ of shape `(d, d)`, such that for every text and every head

$$\text{split\_heads}(X W, h)_i = X W_i$$

### Example

Two heads that each pick one of the four numbers twice: head 0 the first number, head 1 the last one. One product with the joined matrix gives the parts of both.

```python
W0, W1 = np.zeros((4, 2)), np.zeros((4, 2))
W0[0], W1[3] = 1, 1
W = join_projections([W0, W1])
print(W)
X = np.array([[1.0, 2, 3, 4], [5, 6, 7, 8]])
print(split_heads(X @ W, 2))
```

```text output
[[1. 1. 0. 0.]
 [0. 0. 0. 0.]
 [0. 0. 0. 0.]
 [0. 0. 1. 1.]]
[[[1. 1.]
  [5. 5.]]

 [[4. 4.]
  [8. 8.]]]
```

### Rules

- `h` divides `d`.
- `split_heads(x, 1)` is `x` with one more axis in front.
- No loop in either function.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: from the text to the heads</summary>

Cut the last axis while the numbers of a position still lie side by side. Then the heads have to come to the front. See [several heads](seq-attention-mha-split-heads) for the same step with a batch.

</details>

<details>
<summary>Hint 2: what a column of W does</summary>

Column $c$ of $W$ makes number $c$ of every row of $X W$. Which numbers of the result go to head 0? So which columns of $W$ have to be those of $W_0$?

</details>

<details>
<summary>Hint 3: a shape that fits is not enough</summary>

`np.array(parts).reshape(d, d)` has the right shape. Print it for the example and compare its columns with those of $W_0$ and $W_1$.

</details>

## Theory

### Why one product is enough

A matrix product works column by column: column $c$ of $X W$ is $X$ times column $c$ of $W$. If the columns of $W$ are those of $W_0$, then those of $W_1$ and so on, then

$$X \,[\,W_0 \mid W_1 \mid \cdots\,] = [\,X W_0 \mid X W_1 \mid \cdots\,]$$

The result has the parts of the heads side by side, and the cut takes them apart again.

It also shows what heads cost. All small matrices together have $h \cdot d \cdot d/h = d^2$ numbers, the same as one large one. More heads do not make the layer larger. They only make each part shorter.

## Explanation

The parts stand side by side, so they are joined along axis 1. Stacking them and reshaping gives the right shape as well, but `reshape` reads the numbers row by row: the first rows of the result then hold all of $W_0$, and none of its columns is a column of the result. Nothing complains, and the model writes nonsense.

One product with a large matrix is much faster than `h` with small ones, because a processor for matrices is used well only by large products. For learning, the two forms are equal. The gradient of each column depends only on its own head, so the parts stay as separate as if they were stored one by one.

If you load a model from somewhere else, find out how it stores its layers. PyTorch keeps a weight as (outputs, inputs). There the heads are groups of **rows**, and you join along axis 0.

## Afterwards

<details>
<summary>How do the matrices of the heads stand in the one large matrix?</summary>

Side by side, as groups of columns, if the layer computes $X W$. In a weight stored as (outputs, inputs) they are groups of rows.

</details>

<details>
<summary>How many parameters does multi-head attention have for its queries with 8 heads, compared with one head?</summary>

The same, $d^2$. Each of the 8 heads has a matrix of $d \cdot d/8$ numbers.

</details>
