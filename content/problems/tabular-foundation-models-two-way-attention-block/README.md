---
name: tabular-foundation-models-two-way-attention-block
title: Along the rows, then along the columns (attention on a table)
tags: [transformers, attention, tabular]
difficulty: Intermediate
---

## Statement

A sentence is a row of words. A table has two directions, and both matter. What a price means depends on the other cells of its row, such as size and city. Whether it is high depends on the other prices in its column. So a network for tables lets each cell look along its row first, and then along its column.

`table` is $(R, C, d)$: for each of $R$ rows and $C$ columns, a cell with a vector of $d$ numbers. In one step of attention, `w_query`, `w_key` and `w_value`, all $(d, d)$, turn each cell $x$ into its query $x W_q$, its key $x W_k$ and its value $x W_v$. Write three functions, all returning a table $(R, C, d)$:

- `row_wise_attention(table, w_query, w_key, w_value)`: each cell takes from the cells of its own row, itself included.
- `column_wise_attention(table, w_query, w_key, w_value)`: each cell takes from the cells of its own column.
- `two_way_attention_block(table, row_weights, col_weights)`: with `A` for the attention along the rows and `B` for the one along the columns,

$$Y = X + A(X), \qquad Z = Y + B(Y)$$

  `row_weights` and `col_weights` are triples `(w_query, w_key, w_value)`. The result is $Z$.

`scaled_dot_product_attention(query, key, value)` is there for you. It returns the pair `(output, weights)` and works along the axis before the last.

### Example

One cell of a table with 4 rows and 6 columns is changed. Which cells of the result notice it?

```python
rng = np.random.default_rng(0)
table = rng.normal(size=(4, 6, 8))
changed = table.copy()
changed[1, 2] += 1
rows, columns = 0.3 * rng.normal(size=(2, 3, 8, 8))
steps = [lambda t: row_wise_attention(t, *rows),
         lambda t: column_wise_attention(t, *columns),
         lambda t: two_way_attention_block(t, rows, columns)]
marks = [np.abs(f(changed) - f(table)).max(axis=2) > 1e-9 for f in steps]
print("rows     columns  both")
for lines in zip(*marks):
    print("   ".join("".join(".#"[int(v)] for v in line) for line in lines))
```

```text output
rows     columns  both
......   ..#...   ######
######   ..#...   ######
......   ..#...   ######
......   ..#...   ######
```

### Rules

- The scores are divided by $\sqrt{d}$, as `scaled_dot_product_attention` does it.
- The attention along the columns sees the result of the one along the rows, not the old table.
- `table` is not changed.

### Hints

<details>
<summary>Hint 1: which axis is the text?</summary>

The ready function lets the positions on the axis before the last look at each other. All axes before that are done side by side. For $(R, C, d)$, these positions are the columns within one row, and this is the first function already.

</details>

<details>
<summary>Hint 2: the other direction</summary>

`np.swapaxes(table, 0, 1)` is $(C, R, d)$. Attention along its rows is attention along the columns of the table. Swap back at the end.

</details>

## Theory

### How much work it saves

Every cell could look at every other cell at once. With $RC$ cells, these are $(RC)^2$ pairs. Along the rows there are $R \cdot C^2$ pairs, and along the columns $C \cdot R^2$, together

$$R C^2 + C R^2 = R C \,(R + C)$$

For 1,000 rows and 20 columns, this is 20.4 million in place of 400 million. And nothing is out of reach. The third picture of the example shows it: what cell $(1, 2)$ knows goes along its row in the first step and down all columns in the second. After one block, every cell can have heard of every other one.

### The order of the rows does not count

In the attention along a column, a cell takes $\sum_r w_r v_r$, and the weight $w_r$ depends on the contents of row $r$ and not on its place. If the rows are shuffled, the sum has the same terms in another order. So the result is the same, shuffled in the same way. For the columns, the same holds.

For a table, this is right. It does not matter which customer stands in line 7. A network for text needs [an extra signal for the places](research-sinusoidal-positional-encoding), and here one leaves it out on purpose. But then the vector of a cell must say itself which column it is from, for example by its kind or by a mark that is added to all cells of a column.

## Explanation

With all weights at zero, the attention gives zero, and the block returns the table unchanged. That is the use of the two sums, $X + A(X)$ and $Y + B(Y)$: each step adds something to what is there. A block can begin by doing nothing and learn from there.

The number of rows and columns is found in none of the weights. The same block can read a table with 5 rows and one with 5,000, and one with other columns than it was trained on. That is why one network can serve for many tables. How it [predicts a missing cell](tabular-foundation-models-in-context-prediction) without being trained on that table is the next problem.

The whole network has many such blocks. Between them, each cell goes through a small network of its own, as in a transformer for text.

## Afterwards

<details>
<summary>Why are two steps, rows and columns, cheaper than letting all cells look at all cells?</summary>

The number of pairs is $RC(R + C)$ in place of $(RC)^2$. Each cell looks at $R + C$ cells and not at $RC$.

</details>

<details>
<summary>What happens to the result if the rows of the table are shuffled?</summary>

It is shuffled in the same way, and the numbers stay the same.

</details>

<details>
<summary>After the attention along the rows alone, can a cell know something about another row?</summary>

No. Each row was treated by itself. Only the step along the columns connects the rows.

</details>
