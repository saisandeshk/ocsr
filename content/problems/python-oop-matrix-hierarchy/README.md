---
name: python-oop-matrix-hierarchy
title: A child that keeps the promises
tags: [python, classes, matrices]
difficulty: Intermediate
---

## Statement

A diagonal matrix with a million rows has a million numbers that matter, and a million millions of zeros. Storing them all takes 8 terabytes. A class of its own stores only the diagonal, and yet it should be usable wherever somebody expects a matrix.

The class `Matrix` is there already, in the starter. It promises three things: `shape`, `entry(i, j)`, and `times(vector)`, the product with a vector. Its `times` works for every child that has the other two, but it looks at every entry.

Write three children.

- `Dense(rows)` holds all numbers as a list of rows.
- `Diagonal(numbers)` holds only the diagonal. Its `times` takes $N$ steps and not $N^2$.
- `Product(left, right)` stands for the product of two matrices without ever computing it. It needs `shape`, `entry` and a `times` that uses those of its two parts.

### Example

```python
a = Dense([[1, 2], [3, 4]])
d = Diagonal([10, 100])
print(a.times([1, 1]), d.times([1, 1]), d.entry(0, 1))

both = Product(a, d)
print(both.shape, both.entry(1, 1), both.times([1, 1]))
print(Diagonal(range(1_000_000)).times([1] * 1_000_000)[-1])
```

```text output
[3, 7] [10, 100] 0
(2, 2) 400 [210, 430]
999999
```

### Rules

- `entry(i, j)` raises an `IndexError` if there is no such place, also below 0, in every child.
- `times` raises a `ValueError` if the vector has the wrong length, and `Product` raises one if its parts do not fit together. `Matrix.check(vector)` is there for the first.
- `Product.times` multiplies vectors only, never matrices.

### Hints

<details>
<summary>Hint 1: a promise includes the errors</summary>

A list knows `rows[-1]`, and `Diagonal` could return a 0 for any place, even one that does not exist. The base has `check_place(i, j)`. Where do you call it?

</details>

<details>
<summary>Hint 2: in which order?</summary>

$(AB)x = A(Bx)$. The right side needs two products of a matrix with a vector. Which one comes first?

</details>

<details>
<summary>Hint 3: an entry of a product</summary>

Entry $(i, j)$ is the sum over $k$ of $a_{ik} b_{kj}$. How far does $k$ run?

</details>

## Theory

### The promise

Whoever gets a `Matrix` relies on what `Matrix` says, and does not ask which child it is. So every child must keep all of it: take the same arguments, return the same kind of thing, raise the same errors. A child may be faster and may need less memory. It may not surprise.

This rule is named after Barbara Liskov. The well-known example of a violation is a square that descends from a rectangle whose width and height can be set separately. For a square, that cannot be, and a program that sets the width and relies on the old height goes wrong.

### Why the order matters

For matrices with $N$ rows, $AB$ takes $N^3$ steps, and after it $(AB)x$ another $N^2$. $A(Bx)$ takes $2 N^2$. For $N = 1000$ that is a billion against two million. `Product` makes use of this and never forms the matrix.

Two large layers in a row can be replaced by a `Product` of a tall and a wide matrix with little in between: this is the idea of [LoRA](research-lora-delta), and it is always applied in this order.

## Explanation

`Diagonal` overrides `times`, because it knows something that `Matrix` does not: which entries are 0. `Product` overrides it as well. `Dense` could leave it to the base. It has a version of its own here, since walking through rows is faster than asking for each entry.

The checks stand in the base, so that all children raise the same errors with the same words.

SciPy has this family as `scipy.sparse.linalg.LinearOperator`: anything that can be multiplied with a vector. Many algorithms, such as finding the largest eigenvalue, need nothing else, and so they work with matrices that nobody could ever store.

## Afterwards

<details>
<summary>What may a child class change, and what not?</summary>

How it does something: faster, or with less memory. Not what others rely on: the arguments, the kind of result, and the errors.

</details>

<details>
<summary>In which order do you compute $ABx$ for two large matrices and a vector, and why?</summary>

$A(Bx)$. This takes two products with a vector, on the order of $N^2$ steps. Forming $AB$ first takes $N^3$.

</details>
