---
name: tabular-foundation-models-in-context-prediction
title: A network that learns from a table without being trained on it (in-context prediction)
tags: [transformers, attention, tabular]
difficulty: Advanced
---

## Statement

For each new table, one usually trains a new model. A network such as TabPFN does it differently: the whole training table is its *input*, with the new rows below and a gap where their targets should be. One pass, and the gaps are filled. No weight changes. In this problem, you set the weights of such a network by hand, and see how it can work.

There are $n$ known rows with $F$ features, `train_x` $(n, F)$, their targets `train_y` $(n,)$, and $m$ new rows, `new_x` $(m, F)$. Every cell of the table is a vector of $d = F + 3$ numbers, most of them 0. Its channels, counted from 0:

| channel | holds |
|---|---|
| $0, \dots, F - 1$ | the value of feature $f$, in channel $f$ |
| $F$ | the square of that value |
| $F + 1$ | the target |
| $F + 2$ | 1 if the target is missing |

Write three functions:

- `build_table(train_x, train_y, new_x)` returns the table $(n + m, F + 1, d)$. The cell of row $i$ and column $f < F$ holds $x_{if}$ in channel $f$ and $x_{if}^2$ in channel $F$. The last column is for the targets. A known row has its target there in channel $F + 1$. A new row has a 1 in channel $F + 2$, and nothing that hints at a target.
- `matching_weights(n_features, sharpness)` returns the triple `(w_query, w_key, w_value)`, each $(d, d)$, for the attention along the columns. With $\beta$ for the sharpness, all entries are 0 but these, where `[a, b]` says how much of channel $a$ of a cell goes to number $b$ of its query, key or value:
  - `w_query`: $\beta \sqrt{d}$ at $[f, f]$ for each feature, and at $[F + 2, F]$.
  - `w_key`: 1 at $[f, f]$ for each feature, $-\frac{1}{2}$ at $[F, F]$, and $-1000$ at $[F + 2, F]$.
  - `w_value`: 1 at $[F + 1, F + 1]$.
- `in_context_predict(train_x, train_y, new_x, sharpness)` builds the table, sends it once through `two_way_attention_block`, and reads the $m$ predictions, $(m,)$, from channel $F + 1$ of the last column.

`two_way_attention_block(table, row_weights, col_weights)` and `collecting_weights(n_features)`, the triple for the attention along the rows, are there for you.

### Example

The same weights see two different tables, each with 41 known rows. No function is told which rule is behind the numbers.

```python
x, new = np.linspace(-2, 2, 41)[:, None], np.array([[-1.5], [0.0], [1.25]])
print("x squared:", in_context_predict(x, x[:, 0] ** 2, new, 100).round(2))
print("1 - 3x:   ", in_context_predict(x, 1 - 3 * x[:, 0], new, 100).round(2))
print(build_table(np.array([[3.0]]), np.array([7.0]), np.array([[5.0]])))
```

```text output
x squared: [2.26 0.01 1.57]
1 - 3x:    [ 5.5   1.   -2.75]
[[[ 3.  9.  0.  0.]
  [ 0.  0.  7.  0.]]

 [[ 5. 25.  0.  0.]
  [ 0.  0.  0.  1.]]]
```

### Rules

- The features are on a common scale, between about -3 and 3. The sharpness is at least 0.1.
- The predictions stand in the order of `new_x`. The number of new rows changes nothing in any of them.
- The data are not changed.

### Hints

<details>
<summary>Hint 1: filling the feature cells</summary>

With `x` for all $n + m$ rows of features and `f = np.arange(F)`, one line fills the features of all rows: `table[:, f, f] = x`. The squares go to `table[:, :F, F]`.

</details>

<details>
<summary>Hint 2: where the answers are</summary>

The new rows stand below the known ones, so they are the rows from $n$ on. The targets are in the last column.

</details>

## Theory

### What the weights do

**Along the rows.** `collecting_weights` gives every cell the same share of attention, $\frac{1}{F + 1}$, and values that are $F + 1$ times the channels 0 to $F$. So each cell receives the sum over its row. The target cell had nothing in these channels. Now it holds all features $x_i$ of its row and, in channel $F$, the sum of their squares $\|x_i\|^2$.

**Along the columns.** Look at the target cell of a new row $q$. Its channel $F + 2$ is 1. Its query is $\beta \sqrt{d}\, (x_q, 1)$. The key of a known row $i$ is $(x_i, -\frac{1}{2} \|x_i\|^2)$. The score, divided by $\sqrt{d}$, is

$$\beta \left( x_q \cdot x_i - \tfrac{1}{2} \|x_i\|^2 \right) = -\tfrac{\beta}{2} \|x_q - x_i\|^2 + \tfrac{\beta}{2} \|x_q\|^2$$

The last term is the same for all $i$ and drops out in the softmax. What remains is the distance. The nearer a known row is, the more weight it gets. A new row has $-1000$ in its key as well, so no cell listens to a row without a target. The value is the target. Together:

$$\hat y_q = \frac{\sum_i e^{-\frac{\beta}{2} \|x_q - x_i\|^2}\, y_i}{\sum_i e^{-\frac{\beta}{2} \|x_q - x_i\|^2}}$$

This is a mean of the known targets, weighted by nearness. Statistics has had it since 1964 as the method of Nadaraya and Watson.

## Explanation

So "learning from the table" is not a riddle. Attention compares the new row with all known ones and takes from those that are alike. This is a way of learning too, only that it happens in the pass itself. Fitting a model has become reading.

By hand, one gets one fixed method. TabPFN *learns* its weights, and it learns them from millions of made-up tables. Each is drawn from some random rule, one target is hidden, and the network has to guess it. What it ends up with is no longer a single known method. It has seen what tables with few rows and noise tend to look like, and it uses this. On small tables, it is among the best methods there are, in seconds and without any tuning.

The price: for every prediction, the whole training table is read again. Its number of rows enters [the attention along the columns](tabular-foundation-models-two-way-attention-block) as a square. So the method belongs to small and middle-sized tables.

Look at the mark for "missing". A 0 in the target channel alone would not do, since 0 can be a true target. With the mark, the network can tell the two apart.

## Afterwards

<details>
<summary>What is trained when such a network gets a new table?</summary>

Nothing. The table is the input, the weights stay as they are, and the prediction comes out of one pass.

</details>

<details>
<summary>Why does a cell with a missing target need a mark of its own?</summary>

A 0 could be a true target. The mark also lets the network give such rows no weight when it looks for known targets.

</details>

<details>
<summary>What do the predictions look like with a very small sharpness, and with a very large one?</summary>

With a small one, all known rows get almost the same weight, so every prediction is close to the mean of the known targets. With a large one, only the nearest known row counts, and the prediction is its target.

</details>
