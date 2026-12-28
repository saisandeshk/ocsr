---
name: research-adafactor-factored-moment
title: An optimizer that hardly needs memory (Adafactor)
tags: [optimization, memory, training]
difficulty: Advanced
---

## Statement

[Adam](dl-training-adam-full-update) keeps a second number for each weight, the mean of its squared gradients. For a matrix of 50,257 by 768, these are 38.6 million numbers. *Adafactor* keeps only one number for each row and one for each column, 51,025 in all, and guesses the rest from them:

$$V_{ij} = \frac{R_i\, C_j}{\text{mean}(R)}$$

$R_i$ is the mean of the squares in row $i$, and $C_j$ the mean of those in column $j$. A square is large if its row is large, and if its column is.

Write `adafactor_step(w, g, row, col, t)`, one step for a matrix. `w` and `g` are $(n, m)$, `row` is $(n,)$, `col` is $(m,)$, and $t$ is 1 for the first step.

1. Let $S = g^2 + 10^{-30}$ and $\beta = 1 - t^{-0.8}$. Update both means over time, for example `row` as $\beta \cdot \text{row} + (1 - \beta) \cdot (\text{the mean of each row of } S)$.
2. Make $V$ from the new `row` and `col`, and divide: $u = g / \sqrt V$.
3. The typical size of an array is $\text{rms}(x)$, the root of the mean of its squares. If $\text{rms}(u)$ is above 1, divide $u$ by it.
4. The step is $\min\left(0.01, \frac{1}{\sqrt t}\right) \cdot \max\left(0.001, \text{rms}(w)\right) \cdot u$. Subtract it from $w$.

It returns the triple of the new `w`, `row` and `col`.

Write also `stored(shapes)`: how many numbers are kept for the squares of a network, as the pair `(adam, adafactor)`. `shapes` is a list of tuples. Adafactor factors only what has two axes. For a vector, it keeps one number for each entry.

### Example

First, how good is the guess? The gradients here have rows and columns of different size, and noise in every entry. The large ones, which matter most, are guessed well. Then the memory for GPT-2 with its 124 million weights.

```python
rng = np.random.default_rng(0)
g = rng.normal(size=(4, 3)) * [[1], [10], [1], [0.1]] * [1, 1, 5]
w, row, col = adafactor_step(np.ones((4, 3)), g, np.zeros(4), np.zeros(3), 1)
guess = np.sqrt(np.outer(row, col) / row.mean())
for i in range(4):
    print("  true", *np.abs(g[i]).round(2), "  guessed", *guess[i].round(2))

block = [(768, 2304), (768, 768), (768, 3072), (3072, 768)]
block += [(2304,), (768,), (3072,), (768,)] + 4 * [(768,)]
print(stored([(50257, 768), (1024, 768)] + 12 * block + 2 * [(768,)]))
```

```text output
  true 0.13 0.13 3.2   guessed 0.28 0.89 3.07
  true 1.05 5.36 18.08   guessed 1.63 5.26 18.07
  true 1.3 0.95 3.52   guessed 0.33 1.08 3.7
  true 0.13 0.06 0.02   guessed 0.01 0.04 0.14
(124439808, 321617)
```

### Rules

- The mean in the denominator of $V$ is that of the new `row`. The mean of the new `col` is the same number.
- The rate uses the old `w`, before the step.
- `stored` returns two `int`. An empty list gives `(0, 0)`.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axis for the rows?</summary>

`row` has one number for each of the $n$ rows. Along which axis does the mean go, so that $n$ numbers are left?

</details>

<details>
<summary>Hint 2: what happens in the first step</summary>

What is $\beta$ for $t = 1$? What does this do to the zeros in `row` and `col`? Why is no correction as in Adam needed?

</details>

## Theory

### Why this guess is right for rows and columns

Suppose every square is a product, $S_{ij} = a_i b_j$. Then the mean of row $i$ is $a_i \bar b$, the mean of column $j$ is $\bar a\, b_j$, and the mean of all rows is $\bar a\, \bar b$. So

$$\frac{R_i C_j}{\text{mean}(R)} = \frac{a_i \bar b \cdot \bar a\, b_j}{\bar a\, \bar b} = a_i b_j$$

The guess is exact. For real gradients it is not, but a large part of the differences is of this kind: the gradient of a weight is the product of an input and [an error at the output](dl-training-linear-backward). An input that is always large makes its whole row large.

And whatever the squares are, the row means and column means of $V$ are those of $S$. What gets lost is only how a single entry differs from what its row and its column say.

### A rate that nobody sets

$\text{rms}(w)$ in the step means that weights change in proportion to their size, by one percent at most. So there is no learning rate to search for. The bound 0.001 lets weights that start at 0 get away from there.

The $\beta$ depends on the step. At the start it is 0, and the mean over time is what was seen last. After 1,000 steps it is 0.996. It is an average that looks back over a longer and longer time.

## Explanation

The function never needs the matrix of the means over time, only the two vectors. $V$ is built for one step and thrown away. Real code avoids even that: it multiplies `g` by $1 / \sqrt{R_i}$ row by row and by $1 / \sqrt{C_j}$ column by column.

Step 3 is a safety belt. The two vectors follow slowly, so when the gradients suddenly grow, $u$ could be very large.

Adafactor also leaves out the momentum, which saves the other copy of the weights. T5 was trained with it. The price is that training is a bit less steady. Today many large models are trained with [AdamW](dl-training-adamw-decoupled-weight-decay) and spread its memory [over many cards](systems-distributed-zero-optimizer-state-sharding) instead.

[Shampoo](research-shampoo-accumulate) goes the other way. It keeps a whole matrix for the rows and one for the columns, to learn also which rows move together.

## Afterwards

<details>
<summary>What does Adafactor store in place of the squared gradients of an $n \times m$ matrix?</summary>

The mean of each row and the mean of each column, $n + m$ numbers in place of $n \cdot m$.

</details>

<details>
<summary>When is the product of row mean and column mean, divided by the total mean, exact?</summary>

When every entry is the product of a number for its row and one for its column.

</details>

<details>
<summary>Why does Adafactor need no learning rate?</summary>

Its steps are in proportion to the typical size of the weights, one percent of it at most, and the share falls with the root of the number of steps.

</details>
