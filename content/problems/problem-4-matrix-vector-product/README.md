---
name: problem-4-matrix-vector-product
title: One input changes
tags: [math, linear-algebra, matrices]
difficulty: Beginner
---

## Statement

A matrix times a vector is usually taught row by row. Read it by columns, and it says something else: each input $x_j$ has a column of its own, and the output is a mixture of the columns.

$$A x = x_1 \begin{bmatrix} a_{11} \\ a_{21} \\ \vdots \end{bmatrix} + x_2 \begin{bmatrix} a_{12} \\ a_{22} \\ \vdots \end{bmatrix} + \dots$$

This is worth something as soon as a single input changes. In a spreadsheet, or a model with 10,000 inputs of which one is new, nobody has to compute everything again.

Write two functions.

`mix_columns(A, x)` returns $Ax$ as the mixture of the columns. `A` is $(M, D)$ and `x` is $(D,)$, so the result is $(M,)$.

`after_change(y, A, j, delta)` gets an output $y = Ax$, from before. Now the input number `j` has grown by `delta`. Return the new output. It looks at a single column of `A` and at nothing else in it.

### Example

Three inputs, two outputs. The mixture is $2 \cdot (1, 0) + 1 \cdot (3, 1) + 4 \cdot (0, 2) = (5, 9)$. Then the last input falls from 4 to 3, and only its column plays a part.

```python
A = np.array([[1.0, 3.0, 0.0], [0.0, 1.0, 2.0]])
y = mix_columns(A, np.array([2.0, 1.0, 4.0]))
print(y)
print(after_change(y, A, 2, -1.0))
```

```text output
[5. 9.]
[5. 7.]
```

### Rules

- `mix_columns` goes over the columns in a loop. Columns whose input is 0 are not looked at: they may hold anything, even `nan`.
- In `after_change`, all columns but `j` may hold anything too.
- `j` counts from 0.
- Return a new array of floats, and change nothing that is passed in.

### Hints

<details>
<summary>Hint 1: start with nothing</summary>

Begin with $M$ zeros. What do you add for each input? The column number $j$ of an array is `A[:, j]`.

</details>

<details>
<summary>Hint 2: only the difference</summary>

Write down $Ax$ as a mixture, before and after the change. Subtract the two. Which terms are left?

</details>

## Theory

### Why both readings agree

The output number $i$ is $\sum_j a_{ij} x_j$. For a fixed $i$, this is the dot product of row $i$ with $x$. For a fixed $j$, the numbers $a_{ij} x_j$ over all $i$ are $x_j$ times column $j$. The same products are added up, grouped by rows or by columns.

### What linear means

From the column form one reads off at once that

$$A(x + \delta\, e_j) = A x + \delta\, a_j$$

where $e_j$ has a 1 at place $j$ and zeros elsewhere, and $a_j$ is column $j$. The change of the output does not depend on where one starts. Exactly this makes a map linear, and a network with a ReLU in the middle does not have it. So the trick works for one layer and not through the whole network.

The vectors $Ax$ for all possible $x$ are all mixtures of the columns. What lies outside of them, no input can reach. This set is called the column space.

## Explanation

The full product makes $M \cdot D$ multiplications, the update $M$. For a matrix with 10,000 columns, that is a factor of 10,000.

`total += x[j] * A[:, j]` works on an array of floats. If it starts from an array of whole numbers, NumPy refuses to add floats to it. And `y += …` in the second function would change the array of the caller, who may still need it.

After very many updates, the rounding errors add up, so programs that work this way compute the full product again from time to time.

Matrices with mostly zeros are stored by columns or by rows, and the products skip what is not there. When a text is put in as a vector with a 1 at the number of its word, the product is one column of the matrix. That is an [embedding lookup](seq-embeddings-token-embedding-lookup).

## Afterwards

<details>
<summary>What is $Ax$, read by columns?</summary>

A mixture of the columns of $A$, in which column $j$ counts $x_j$ times.

</details>

<details>
<summary>One input of $y = Ax$ grows by $\delta$. What is the new output?</summary>

$y + \delta$ times the column of that input. The rest of the matrix is not needed.

</details>

<details>
<summary>What do you get if $x$ has a single 1 and otherwise zeros?</summary>

The column at that place.

</details>
