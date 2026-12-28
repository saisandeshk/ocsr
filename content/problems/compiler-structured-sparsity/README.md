---
name: compiler-structured-sparsity
title: Two of every four, a pattern that the chip can use (N:M sparsity)
tags: [compilers, compression, hardware]
difficulty: Advanced
---

## Statement

If [half of the weights](systems-perf-magnitude-pruning) are 0, a matrix product should need half the time. On a graphics card it does not. The zeros lie anywhere, and the arithmetic units, which work in lockstep, would have to find out for each row how many products there are.

A pattern solves this. In every group of four neighbors in a row, exactly two weights stay. Then each group needs two products, always, and the hardware can be built for that. NVIDIA's cards have such units since 2020. The model stores, for each group, two weights and two small numbers that say where in the group they were.

Write two functions, for groups of `m` weights of which `n` stay. `W` is $(R, C)$, and $C$ is a multiple of `m`.

- `squeeze(W, n=2, m=4)` returns the pair `(values, places)`, two arrays of the shape $(R, C/m, n)$. `values` holds the `n` weights with the largest absolute values of each group, in the order in which they stood there. `places` holds their places in the group, from 0 to $m - 1$, as `uint8`.
- `product(values, places, x, m=4)` returns the product of the squeezed matrix with `x`, $(C,)$, as an array $(R,)$. It uses each stored value once, and never builds the matrix again.

### Example

One row with two groups. In the first one, 3 and −2 stay, and in the second one 1 and 4.

```python
W = np.array([[3.0, 0.5, -2.0, 0.1, 1.0, 0.2, 0.3, 4.0]])
values, places = squeeze(W)
print(values.tolist(), places.tolist())
x = np.array([1.0, 1.0, 10.0, 1.0, 1.0, 1.0, 1.0, 100.0])
print(product(values, places, x), W @ x)
```

```text output
[[[3.0, -2.0], [1.0, 4.0]]] [[[0, 2], [0, 3]]]
[384.] [385.1]
```

### Rules

- Of equal absolute values, the ones that stand first stay.
- The places in a group are in increasing order.
- No loops in Python: a matrix with a million weights is squeezed at once.
- Nothing that is passed in gets changed, and `values` has the `dtype` of `W`.

### Hints

<details>
<summary>Hint 1: groups as an axis</summary>

One `reshape` turns the row into groups of `m`. After that, everything happens along the last axis.

</details>

<details>
<summary>Hint 2: first who stays, then in which order</summary>

A sort by size says which places stay, but in the wrong order. A second sort, of the places themselves, puts that right. `np.take_along_axis` fetches the weights that belong to them.

</details>

<details>
<summary>Hint 3: from the place in a group to the place in x</summary>

Group number $g$ begins at $g \cdot m$. If you add that to the places, you have an index into `x` for every stored value.

</details>

## Theory

### What it saves

A weight of 16 bits and a place out of four, which takes 2 bits: two of each for a group are 36 bits instead of 64. So the matrix shrinks to 56%, and the products are half as many.

### What it costs

The rule is stricter than "the smallest half goes". If a group has four large weights, two of them have to go. If another has four tiny ones, two stay. So the error is larger than with free choice. The larger the groups, the more freedom there is, and the harder it is for the hardware: with groups of 16 of which 8 stay, one is close to free choice.

Which weights lie together in a group is only a matter of how the inputs are numbered. One can change the order of the columns, and the order of `x` with it, so that the large weights spread over the groups. The result of the product is the same, and less is lost.

## Explanation

`x[starts + places]` is the heart of it: for each stored value, the input that belongs to it. In hardware this is a small switch in front of each multiplier, which picks one of four inputs. That is all the additional circuit that this needs, and the reason why the pattern was chosen.

In `product`, NumPy makes an array with all inputs that were picked, so it is no faster than the full product. The numbers are what counts here: half of the multiplications.

The other kind of structure is to take out whole neurons, that is, whole columns. The matrix gets smaller, any hardware is faster with it, and the layer before it shrinks too. But it is the coarsest rule, and costs the most accuracy.

## Afterwards

<details>
<summary>Why does a matrix with half of its weights at 0 not run faster on a graphics card?</summary>

The units work in lockstep on full rows. If the zeros lie anywhere, each row would need another number of products, and somebody would have to find out which.

</details>

<details>
<summary>What does "2:4" mean, and what is it good for?</summary>

In each group of four weights, two may differ from 0. Every group then needs exactly two products, and hardware can be built for that.

</details>
