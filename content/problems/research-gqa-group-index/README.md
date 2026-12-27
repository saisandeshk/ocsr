---
name: research-gqa-group-index
title: "Turn a finished model into a grouped one"
tags: [attention, transformers, inference, research-papers]
difficulty: Intermediate
---

## Statement

[Grouped-query attention](seq-attention-grouped-query-attention) makes the store of a model smaller, but what about a model that is trained already, with a head of keys and values for each query head? The paper on grouped attention has an answer: replace the heads of each group by their mean, and train a little more. That saves most of the cost of a new training.

**Who belongs to which group.** `group_index(head, n_heads, n_kv)` returns the group of a query head, a whole number from 0 to `n_kv - 1`. The groups are equally large and consist of neighbors.

**The new weights.** `pool_heads(weight, n_heads, n_kv)` takes the matrix for the keys, or that for the values, of shape `(d, n_heads * w)`. The columns of a head stand together. It returns `(d, n_kv * w)`: for each group, the mean of the matrices of its heads.

```text
weight    |  h0  |  h1  |  h2  |  h3  |    n_heads = 4
               \  /          \  /
pooled         | g0 |        | g1 |        n_kv = 2
```

### Example

Four heads with two columns each become two. The first group has the columns 0, 1 and 2, 3, so its result is their mean: 1, 2.

```python
print([group_index(h, 8, 2) for h in range(8)])
weight = np.array([[0.0, 1, 2, 3, 4, 5, 6, 7]])
print(pool_heads(weight, n_heads=4, n_kv=2))
```

```text output
[0, 0, 0, 0, 1, 1, 1, 1]
[[1. 2. 5. 6.]]
```

### Rules

- `n_kv` divides `n_heads`, and `n_heads` divides the number of columns.
- With `n_kv=n_heads` the weights stay as they are. With `n_kv=1` one head is left, the mean of all.
- No loop in `pool_heads`. The weights that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: the size of a group</summary>

How many query heads does each group have? How often does this number fit into the number of a head?

</details>

<details>
<summary>Hint 2: give the axes their names</summary>

The columns are numbered by three things: the group, the place of the head in it, and the column within the head. Which shape makes three axes of them?

</details>

<details>
<summary>Hint 3: what disappears</summary>

The mean is taken over one of these three axes. After that, two of them have to be joined again.

</details>

## Theory

### Why a mean, and why of the weights

Keys are linear in the weights: $K_h = X W_h$. So the mean of the matrices gives the mean of the keys that the old heads would have computed:

$$X \cdot \tfrac{1}{g} \sum_h W_h = \tfrac{1}{g} \sum_h X W_h$$

If the heads of a group had the same keys and values, nothing would change at all. In a real model they differ, and the queries were trained for the old ones. That is why some more training is needed.

## Explanation

`weight.reshape(d, n_kv, per_group, w)` numbers the columns as they lie in memory: group, head, column. After the mean over the heads, the last two axes are joined. If the numbers of groups and of heads in a group are exchanged, the shape of the result is right for `n_kv = 2` of 4 heads, and heads 0 and 2 are mixed.

The authors also tried to keep the first head of each group and drop the others, and to start with random weights. The mean was best. With about 5% of the original training, the converted model came close to the one with all heads.

The matrices for the queries and for the output stay as they are, since there are as many query heads as before.

## Afterwards

<details>
<summary>How do you make a model with grouped attention out of a finished one?</summary>

Take the mean of the key matrices and of the value matrices within each group, keep the rest, and train a little more.

</details>

<details>
<summary>Why does the mean of the matrices give the mean of the keys?</summary>

The keys are the text times the matrix, and that is linear.

</details>
