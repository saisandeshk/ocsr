---
name: problem-134-sgd-update
title: When a word occurs twice in the batch
tags: [embeddings, indexing, sgd]
difficulty: Intermediate
---

## Statement

A table of word vectors has 100,000 rows. A batch contains perhaps 500 words, so in one step of training only 500 rows get a gradient. Computing the whole table anew would be a waste. One goes to the rows in question and changes them where they stand.

Then comes a trap. "The" occurs forty times in this batch, and each time it has another gradient. All forty belong to the same row, and all have to count. For row $i$,

$$W_i \leftarrow W_i - \eta \sum_{n\,:\,\text{ids}_n = i} g_n$$

Write `update(W, ids, grads, rate)`. `W` is $(V, D)$. `ids` is an array of row numbers of any shape, for example $(B, T)$ for $B$ sentences of $T$ words. `grads` has the same shape with $D$ added at the end, here $(B, T, D)$: the gradient for each place. Change `W` itself, and return nothing.

### Example

Row 2 occurs three times, row 0 once, and row 1 not at all.

```python
W = np.zeros((3, 2))
ids = np.array([[2, 0], [2, 2]])
grads = np.array([[[1.0, 0.0], [5.0, 5.0]], [[1.0, 0.0], [1.0, 3.0]]])
update(W, ids, grads, rate=0.1)
print(W)
```

```text output
[[-0.5 -0.5]
 [ 0.   0. ]
 [-0.3 -0.3]]
```

### Rules

- Every occurrence of a row counts.
- `W` is changed in place. Rows that do not occur are not touched, and `ids` and `grads` stay as they are.
- `ids` may be empty.
- No table of the size of `W` is built, and there is no loop over the words. The tests use a table with 200,000 rows and take many steps.

### Hints

<details>
<summary>Hint 1: what NumPy does</summary>

Try `x = np.zeros(3); x[[1, 1, 1]] += 1` and look at `x`. In which order do reading, adding and writing happen here?

</details>

<details>
<summary>Hint 2: a function for it</summary>

Every operation of NumPy such as `np.add` or `np.subtract` has a method `.at`. What does its documentation say about indices that occur more than once?

</details>

## Theory

### Where the sum comes from

One can write "look up row $i$" as a product: a row of zeros with a single 1 at place $i$, times $W$. For all $N$ words of the batch, these rows form a matrix $S$ of shape $(N, V)$, and the looked-up vectors are $E = S W$. If $G$ is the gradient for $E$, then the gradient for $W$ is

$$\frac{\partial L}{\partial W} = S^\top G$$

Row $i$ of this is the sum of the rows $n$ of $G$ for which $S$ has a 1 at place $i$. So looking up copies a row to several places, and going back adds up what comes from them. It is like that everywhere: what is used several times collects its gradients.

## Explanation

`W[ids] -= rate * grads` looks right and is wrong. NumPy first reads all rows into a new array, then subtracts, and then writes all of them back. If a row occurs three times, it is written three times, and the last one wins. There is no error and no warning. The loss still falls, since *some* gradient is used, only more slowly for frequent words.

`np.subtract.at` goes through the places one by one, so nothing is lost. If one needs it still faster, one sorts by row number and adds up neighbors, or uses `np.bincount` for each column.

In PyTorch it is the same: `index_add_` adds up, and writing to an index does not. The layer `nn.Embedding` does it right on its way back. By default it builds a gradient as large as the whole table, mostly zeros. With `sparse=True` it keeps only the rows that occur.

[Momentum](dl-training-sgd-momentum) and [Adam](dl-training-adam-full-update) do not fit this well. They keep a memory for each weight, which should fade in every step, also for rows that did not occur. The sparse versions let it fade only when the row occurs again.

## Afterwards

<details>
<summary>What does `x[[1, 1, 1]] += 1` do in NumPy?</summary>

It adds 1 only once. All reads happen before all writes.

</details>

<details>
<summary>What is the gradient of a table row that was looked up several times?</summary>

The sum of the gradients from all places where it was used.

</details>

<details>
<summary>Why does one update only some rows of an embedding table?</summary>

All other rows have the gradient 0. Computing them would take most of the time and change nothing.

</details>
