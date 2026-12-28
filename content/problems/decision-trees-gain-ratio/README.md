---
name: decision-trees-gain-ratio
title: The customer number explains everything (gain ratio)
tags: [decision-trees, information-theory]
difficulty: Intermediate
---

## Statement

A tree may ask questions with many answers: "which city?" has one branch for each. Then there is a question that always wins: "which customer number?" Each branch holds a single row, every group is pure, and the gain is as large as it can be. For the next customer, the tree has no branch.

The *gain ratio* asks how much a question had to split the rows for its success. With the entropy $H$ in bits, the shares $p_v$ of the values of a column, and the labels $y_v$ of the rows with the value $v$:

$$\text{gain} = H(y) - \sum_v p_v\, H(y_v), \qquad \text{ratio} = \frac{\text{gain}}{-\sum_v p_v \log_2 p_v}$$

The denominator is the entropy of the column itself. For 16 different numbers it is 4 bits, and for a question that halves the rows it is 1.

The ratio has a weakness of its own: if a column is nearly constant, the denominator is tiny. The program C4.5 avoids both traps with a rule in two steps. First it drops all columns whose gain is below the *mean* gain of all columns. Among the rest, it takes the one with the largest ratio.

- `gain_and_ratio(column, labels)` returns the pair of floats. Both arguments are $(N,)$, with values of any kind.
- `choose(table, labels)` returns the name of the column that C4.5 takes. `table` is a dictionary from names to columns.

### Example

Sixteen customers. The number has the largest gain, and the contract the largest ratio.

```python
labels = np.array([0] * 8 + [1] * 8)
table = {
    "number": np.arange(16),
    "contract": np.array(list("aaaaaaab" + "abbbbbbb")),
    "city": np.array(list("RRRROOOO" + "RROOOOPP")),
    "vip": np.array(list("nnnnnnnn" + "nnnnnnny")),
}
for name, column in table.items():
    print(name, np.round(gain_and_ratio(column, labels), 3))
print(choose(table, labels))
```

```text output
number [1.   0.25]
contract [0.456 0.456]
city [0.156 0.111]
vip [0.066 0.194]
contract
```

### Rules

- A column with a single value has the gain 0 and the ratio 0, without a warning.
- A gain counts as below the mean only if it is smaller by more than `1e-12`.
- If several columns have the same ratio, the first one in the table wins. The table has at least one column.

### Hints

<details>
<summary>Hint 1: one helper for three entropies</summary>

The labels, the labels inside a group, and the column itself: each needs the entropy of an array of anything. `np.unique(values, return_counts=True)` gives the counts.

</details>

<details>
<summary>Hint 2: the groups</summary>

`labels[column == v]` holds the labels of one group. Its weight in the mean is its share of the rows.

</details>

## Theory

### How much a useless column gains

Take a column without any information. With $m$ different values, it still has some gain, because small groups are purer by accident. On average, the gain for two classes is about

$$\frac{m - 1}{2 N \ln 2}\ \text{bits}$$

It grows with the number of values and not with their worth. With one row per value it reaches all of $H(y)$. So a comparison by gain alone is a competition for the number of values, and something has to be subtracted or divided.

### Why divide by the entropy of the column

The denominator is the number of yes-or-no questions needed to tell somebody in which branch a row is. The ratio is the information about the label for each bit that is spent on the branch.

## Explanation

Even the two steps together are no proof against numbers. For $N$ rows and two equally frequent classes, the customer number has the ratio $1 / \log_2 N$, which is 0.28 for 12 rows. A real but weak column can have less than that. And the huge gain of the number raises the mean, so that good columns may be dropped in the first step. A number that identifies rows should be thrown out by a person and not by a formula.

CART, the family of trees in scikit-learn, takes another way out: every question has two answers. A column with many values then has to be asked several times, and pays with depth. There remains a [milder form of the same error](decision-trees-feature-importance), because many values offer many thresholds.

LightGBM and CatBoost handle columns such as cities by replacing each value by a [number made from the target](research-catboost-ordered-encoding), and have to take care of the same trap there.

## Afterwards

<details>
<summary>Why does the plain information gain love a customer number?</summary>

Each value has a single row, so every group is pure. The gain is the largest possible, and for new customers it is worth nothing.

</details>

<details>
<summary>By what does the gain ratio divide?</summary>

By the entropy of the column itself: how finely it splits the rows.

</details>

<details>
<summary>Which new weakness does the ratio bring, and how does C4.5 avoid it?</summary>

A nearly constant column has a tiny denominator. C4.5 considers only columns whose gain is at least the mean gain.

</details>
