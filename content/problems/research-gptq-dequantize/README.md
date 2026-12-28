---
name: research-gptq-dequantize
title: Protect the few inputs that matter (AWQ)
tags: [quantization, linear-algebra]
difficulty: Intermediate
---

## Statement

In a language model, a few inputs of each layer are much larger than all others, for nearly every text. The weights behind them decide the output, and if they are rounded coarsely, the model says nonsense. One could keep them in 16 bits. *AWQ* does it with a trick that needs no second format: multiply such a column of weights by a number $s_j > 1$ before rounding, and divide its input by the same number afterwards. The product $W x$ does not change. But the rounding error of this column is divided by $s_j$ too.

Write

- `importance(X)`: the mean absolute value of each input, shape $(D,)$, from a table $X$ of $N$ typical inputs.
- `rounded(W, s, levels=7)`: the weights that the layer *really* uses then. Multiply column $j$ of `W`, $(M, D)$, by $s_j$. Round each row with its own scale, the largest absolute value of the row divided by `levels`. Divide column $j$ by $s_j$ again. Return the result as floats, $(M, D)$.
- `best_power(W, X, powers, levels=7)`: with $s_j = \text{importance}_j^{\,p}$, try each power $p$ in the list. Return the one with the smallest mean squared error of the outputs $X W^\top$, and the first of several equal ones.

### Example

Two of the 64 inputs are fifty times as large as the others.

```python
rng = np.random.default_rng(0)
X, W = rng.normal(size=(500, 64)), rng.normal(size=(16, 64))
X[:, [3, 40]] *= 50
s = importance(X)
for p in (0, 0.25, 0.5, 1):
    wrong = X @ (rounded(W, s**p) - W).T
    print(p, np.mean(wrong**2).round(2))
print(best_power(W, X, [0, 0.25, 0.5, 1]))
```

```text output
0 80.7
0.25 12.72
0.5 16.71
1 64.91
0.25
```

### Rules

- Round with `np.rint`. No row of `W` is all 0, and no input is 0 all the time.
- With $p = 0$, all $s_j$ are 1, and that is plain rounding.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a column or a row?</summary>

`s` has one number per column, and the scales have one number per row. For which of the two does NumPy need a second axis, so that it stretches in the right direction?

</details>

<details>
<summary>Hint 2: the error of the output</summary>

The outputs of the layer for all inputs are `X @ W.T`. With the other weights, they are `X @ V.T`. A single product with the difference is enough.

</details>

## Theory

### Why it helps, and why not without a limit

Within a row, every weight is off by up to half a step, whatever its size. After the division by $s_j$, the error of column $j$ is $\frac{1}{2 s_j}$ steps. In the output, it is multiplied by the size of input $j$. So a large input wants a large $s_j$.

But the column gets larger, and with it the largest value of the row, and with it the step for *all* columns. If a single column is blown up a hundred times, its neighbors are rounded to 0. The power $p$ is the dial between the two: 0 protects nobody, and 1 protects the large ones completely, at the expense of all others. The best value lies in between, and one finds it by trying about twenty.

### Where the division goes

Dividing the inputs costs nothing in practice. The layer before this one multiplies by its own weights, or has a normalization with a factor per number. The $\frac{1}{s_j}$ can be put in there once and for all.

## Explanation

`rounded` returns the weights with the $s_j$ divided out again. That is how one measures the method. A real layer keeps the whole numbers of the blown-up table, and the $\frac{1}{s_j}$ sit in the layer before.

A few large inputs are no accident. They have been seen in all large transformers, often in the same positions for every text. The reason is not fully understood.

[GPTQ](research-gptq-quantize) corrects the errors of rounded weights with those that are not rounded yet. AWQ makes smaller errors where it counts. The second one never looks at how the inputs go together, so it needs fewer texts, and it depends less on which ones.

## Afterwards

<details>
<summary>How does AWQ make the rounding error of an important column smaller without more bits?</summary>

It multiplies the column by a number above 1 before rounding and divides its input by the same number. The product is unchanged, and the error of the column is divided by this number.

</details>

<details>
<summary>Why not make this number as large as possible?</summary>

The column then sets the scale of the whole row, and the steps become coarse for all other weights.

</details>
