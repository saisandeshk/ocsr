---
name: feature-selection-relief-weights
title: Two columns that are useless alone (Relief)
tags: [feature-selection, nearest-neighbors]
difficulty: Intermediate
---

## Statement

A lock opens if exactly one of two switches is on. Look at each switch alone: whether it is on or off, the lock is open in half of the cases. Every method that judges one column at a time, such as a correlation or a [chi-square test](data-science-categorical-association), throws both switches out.

*Relief* judges columns by neighbors. For each row it looks for the closest row with the *same* label, the hit, and the closest one with *another* label, the miss. A good column has nearly the same value in the hit, and another one in the miss. So for each row $i$ and each column $d$, add

$$w_d \leftarrow w_d + \frac{1}{N} \Big( \lvert z_{id} - z_{\text{miss}, d} \rvert - \lvert z_{id} - z_{\text{hit}, d} \rvert \Big)$$

$z$ is the table with each column brought to the range from 0 to 1: subtract the smallest value of the column, and divide by the difference between the largest and the smallest. The distance of two rows is the sum of the absolute differences over all columns of $z$.

Write `relief_weights(X, y)`. `X` is $(N, D)$, and `y` is $(N,)$ with labels of any number of classes. Return the weights, $(D,)$.

### Example

The label is 1 if exactly one of the first two columns is above 0.5. The other four are noise, in units that are a thousand times as large. The correlation sees nothing.

```python
rng = np.random.default_rng(0)
X = rng.random((300, 6)) * [1, 1, 1000, 1000, 1000, 1000]
y = ((X[:, 0] > 0.5) ^ (X[:, 1] > 0.5)).astype(int)
print(np.array([np.corrcoef(column, y)[0, 1] for column in X.T]).round(2))
print(relief_weights(X, y).round(2))
```

```text output
[ 0.02 -0.01  0.05 -0.04  0.01  0.  ]
[ 0.08  0.11 -0.01  0.01 -0.01 -0.02]
```

### Rules

- A row is not its own hit. A hit or a miss at the same distance as others is the one with the smallest row number.
- A row without any hit, because it is the only one of its class, adds nothing. If there is only one class, all weights are 0.
- A constant column becomes 0 everywhere and has the weight 0, without a warning.
- The sum is divided by $N$, the number of all rows. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: first the units</summary>

If you compute the distances from `X`, the columns with the large numbers alone decide who is a neighbor. Which of the steps have to use $z$?

</details>

<details>
<summary>Hint 2: the closest among some</summary>

`np.where(y == y[i], distances, np.inf).argmin()` finds the closest row with the same label. What must be done with row $i$ itself?

</details>

## Theory

### Why neighbors see what single columns do not

Think of a square with four fields, open and closed like on a chessboard. A row in the middle of a field has its hit in the same field. Its miss is in one of the fields beside it, and to get there, one of the two switches has to change. So on average the miss differs more in the two important columns than the hit does. In a noise column, both differ equally much, and the parts cancel.

The question is asked close to each row, while all other columns are nearly fixed. That is why columns that work only together are found.

## Explanation

A weight above 0 means that the column separates neighbors of different classes. Around 0 it is noise. The absolute size says little, and one compares it with a column of random numbers that one adds oneself.

The method has a natural enemy, which is the number of columns. With two important columns and two hundred others, the closest row is decided by the noise, and hit and miss are both strangers. So it can find pairs among ten or thirty columns, and not among thousands. A remedy is to throw out the worst tenth, to compute anew, and to repeat.

The version with one neighbor trembles, since a single wrong label spoils several hits. *ReliefF* takes the mean over ten hits and ten misses, and with several classes it weights the misses by how frequent their class is.

A [tree](decision-trees-best-split-minimal-tree) has the same trouble with the lock as the single-column methods: the first question gains nothing, whichever it is. Deep trees and forests find the way by accident and then go on quickly.

## Afterwards

<details>
<summary>For which columns do correlation and chi-square fail as a judge?</summary>

For those that say something only together with others, such as two switches of which exactly one has to be on.

</details>

<details>
<summary>What does Relief compare for each row?</summary>

The closest row with the same label and the closest one with another label. A good column differs in the second and hardly in the first.

</details>

<details>
<summary>What makes Relief fail with thousands of columns?</summary>

The neighbors are decided by the noise columns. Hit and miss are then random rows.

</details>
