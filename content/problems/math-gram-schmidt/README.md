---
name: math-gram-schmidt
title: Right angles, one vector at a time
tags: [math, linear-algebra, orthogonality]
difficulty: Intermediate
---

## Statement

Coordinates are most convenient if the axes stand at right angles and have length 1. Then a coordinate is one dot product, and no axis gets in the way of another. *Gram-Schmidt* makes such axes out of any vectors that are not mixtures of each other. It takes them one after the other. From each, it subtracts the shadow that the vector casts on the axes that are finished, and scales what is left to length 1.

For an axis $q$ of length 1, the shadow of $v$ on it is $(q \cdot v)\, q$.

Write `gram_schmidt(vectors)`. `vectors` is $(K, D)$ with a vector in each row, $K \le D$. Return the axes as an array $(K, D)$, in the same order.

### Example

The first axis points along $(3, 4)$. What is left of $(1, 2)$ after its shadow is gone stands at a right angle to it.

```python
Q = gram_schmidt(np.array([[3.0, 4.0], [1.0, 2.0]]))
print(Q)
print(np.allclose(Q @ Q.T, np.eye(2)))
```

```text output
[[ 0.6  0.8]
 [-0.8  0.6]]
True
```

### Rules

- Axis number $k$ is what is left of vector number $k$, not its opposite.
- No vector is a mixture of the others.
- Vectors may point nearly the same way. The dot product of two different axes must then still be below `1e-6`. The order of the subtractions decides whether this works.
- `vectors` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: from the vector itself or from the rest?</summary>

You have subtracted the shadow on the first axis. Now comes the second axis. You can compute its shadow from the original vector or from what is left of it. On paper, both are the same. What if the first subtraction has left a small rounding error?

</details>

<details>
<summary>Hint 2: the last step</summary>

When is what is left scaled to length 1, before or after all shadows are gone?

</details>

## Theory

### Why one subtraction does not spoil the others

After the shadow on $q_1$ is gone, the rest $w = v - (q_1 \cdot v)\, q_1$ is at a right angle to $q_1$, because $q_1 \cdot w = q_1 \cdot v - (q_1 \cdot v)(q_1 \cdot q_1) = 0$. Now a multiple of $q_2$ is subtracted. $q_2$ itself is at a right angle to $q_1$, so the rest stays that way.

### Two versions that are equal on paper

The *classical* version computes all shadows from the original $v$. The *modified* one computes each from what is left. The first one never looks at its own rounding errors. If $v$ is close to the axes that exist, nearly everything is subtracted, and a tiny rest of about $10^{-8}$ of the length remains. An error of $10^{-16}$ is then no longer small beside it, and scaling to length 1 makes it a hundred million times larger. The modified version finds the error of one step in the next one and takes it away.

## Explanation

The loop overwrites `w` with each shadow that is gone, and this one habit makes it the modified version. `v - (Q @ v) @ Q`, in one line, is the classical one. For the three vectors $(1, \varepsilon, 0, 0)$, $(1, 0, \varepsilon, 0)$, $(1, 0, 0, \varepsilon)$ with $\varepsilon = 10^{-8}$, it returns two "axes" with an angle of 60 degrees between them.

Even the modified version is not perfect. For very bad vectors, one runs it twice, or uses [mirrors](math-householder-reflections), which never lose the right angles.

If a vector is a mixture of the earlier ones, nothing is left of it except rounding errors, and dividing by their length gives a random direction. A program that cannot trust its input has to look at this length first.

Written with columns, the same calculation is the [QR decomposition](math-qr-decomposition). Among language models, one meets it where weights are initialized as orthogonal matrices, and in optimizers such as Shampoo and Muon, which make update directions orthogonal.

## Afterwards

<details>
<summary>How does Gram-Schmidt get the next axis?</summary>

It subtracts from the vector its shadows on all axes so far, and scales the rest to length 1.

</details>

<details>
<summary>Why does one compute each shadow from what is left, and not from the original vector?</summary>

Then the rounding error of one step is seen and removed in the next. Otherwise the axes of nearly parallel vectors lose their right angles.

</details>

<details>
<summary>What happens if a vector is a mixture of the ones before it?</summary>

Nothing but rounding errors is left, and scaling them gives a random direction.

</details>
