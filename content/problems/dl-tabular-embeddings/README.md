---
name: dl-tabular-embeddings
beside: dl-training-representation-learning
title: Saturday lies next to Sunday (networks for tables)
tags: [deep-learning, tabular, embeddings]
difficulty: Intermediate
---

## Statement

A table of sales has columns with numbers, such as the price, and columns with names: the weekday, the shop, the brand. A network wants numbers. [One column for each name](math-one-hot-encoding) works for seven days. For 10,000 brands it does not, and it says that all of them are equally different from each other.

So one does with names what language models do with words. Each name gets a short row of numbers in a table, an *embedding*, and the network learns these rows along with its weights. Names that act alike get rows that are alike.

One thing has to be thought of beforehand: the names that nobody has seen yet. Code 0 is kept for them. And its row has to be trained as well, or it is random when it is needed. For this, rare names of the training data get the code 0 too.

- `make_codes(values, at_least=1)` returns a dict with a code for each name that occurs at least so many times in the list `values`: 1, 2, 3 and so on, in the order of their first appearance.
- `look_up(values, codes)` returns the codes of a list of names, $(N,)$, as whole numbers, and 0 for every name that has none.
- `network_input(numbers, codes, tables)` builds the rows for the network. `numbers` is $(N, F)$. `codes` is $(N, C)$, with a column for each of the $C$ columns of names. `tables` is a list of $C$ arrays, table $c$ with the shape $(K_c, d_c)$. The result has $F + d_1 + \dots + d_C$ columns: the numbers, then the row from each table, in order.
- `table_gradients(grad, codes, tables)` is the way back. `grad` is the gradient for the result of `network_input`, in its shape. Return a list with the gradient for each table, in the shape of the table.

### Example

Sales from seven weekdays and three shops. The office shop sells little at the weekend, the one at the beach a lot. A small network learns this, with two numbers for each name. Then: how far apart do the days lie?

```python
rng = np.random.default_rng(1)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
day, shop = rng.integers(7, size=1500), rng.integers(3, size=1500)
sales = np.array([30, 10, 20])[shop] + np.array([-25, 40, 5])[shop] * (day >= 5)
y = (sales - sales.mean()) / sales.std()

names = make_codes([days[i] for i in day])
codes = np.column_stack([look_up([days[i] for i in day], names), shop + 1])
tables = [rng.normal(0, 0.3, (8, 2)), rng.normal(0, 0.3, (4, 2))]
W, b, c = rng.normal(0, 0.5, (4, 16)), np.zeros(16), np.zeros(16)
for _ in range(3000):
    X = network_input(np.zeros((1500, 0)), codes, tables)
    h = np.tanh(X @ W + b)
    slope = 2 * (h @ c - y) / 1500
    back = slope[:, None] * c * (1 - h**2)
    grads = table_gradients(back @ W.T, codes, tables)
    tables = [t - 0.2 * g for t, g in zip(tables, grads)]
    W, b, c = W - 0.1 * X.T @ back, b - 0.1 * back.sum(0), c - 0.1 * h.T @ slope
print("loss", np.mean((h @ c - y)**2).round(3))
row = {name: tables[0][code] for name, code in names.items()}
for a, z in (("Mon", "Tue"), ("Sat", "Sun"), ("Fri", "Sat")):
    print(a, z, np.linalg.norm(row[a] - row[z]).round(2))
```

```text output
loss 0.0
Mon Tue 0.18
Sat Sun 0.06
Fri Sat 1.82
```

Nobody has told the network what a weekend is.

### Rules

- Names are compared as they are: "Mon" and "mon" are two.
- $F$ may be 0, and so may $C$.
- A code that occurs several times gets the sum of its gradients, one that does not occur gets 0.
- No loop over the $N$ rows in the last two functions. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: counting in the order of appearance</summary>

`collections.Counter` counts, and it keeps the names in the order in which they first came up.

</details>

<details>
<summary>Hint 2: picking rows</summary>

`table[column]` with an array of codes gives a row for each of them, $(N, d_c)$. What is left is to put the pieces side by side.

</details>

<details>
<summary>Hint 3: the way back</summary>

Which columns of `grad` belong to table $c$? Keep a counter for where the next piece begins. Then [add each row to the place it came from](seq-embeddings-embedding-backward), also if the place comes up again.

</details>

## Theory

### Why similar names end up close to each other

The gradient for the row of "Sat" comes from all sales on Saturdays, that for "Sun" from all on Sundays. In the example, both groups look alike in every shop. So whenever the two rows are at the same place, they are pushed the same way. If another column told Saturdays and Sundays apart, they would move apart.

With one column per name, the first layer of a network has a row of weights for each name too. That is the same as an embedding, with as many numbers as the layer has units. The short row in between forces the names to share a few properties.

### How many numbers for a name?

There are rules of thumb, such as half the number of names, and at most 50. What decides is how many rows there are for each name. A brand with ten sales cannot fix 50 numbers.

## Explanation

The code 0 is where such models fail in use. If all names of the training data have codes of their own, row 0 is never picked, gets no gradient, and stays as it was drawn. A new shop then gets a random forecast, and nobody is warned. With `at_least=5`, the row of the rare ones becomes "some shop we know little about", and that is what a new shop is.

The learned rows can be used elsewhere. One can put them into boosted trees as columns, or draw a map of all brands.

Are networks the right thing for tables? With a few thousand rows and mixed columns, [boosted trees](ensembles-histogram-boosting) are hard to beat and need far less care. Embeddings pay off with names that have very many values, with a lot of rows, and where the table meets texts or pictures. Numbers should be [scaled](math-feature-scaling) before they enter the network. A tree does not mind their scale, a network does.

## Afterwards

<details>
<summary>How does a network take in a column with names?</summary>

Each name has a number, and the number picks a row from a table. The rows are learned along with the weights.

</details>

<details>
<summary>What does the model do with a name that was not in the training data, and what has to be done for it?</summary>

It gets the row with the code 0. During training, rare names have to be given this code, so that the row is trained too.

</details>

<details>
<summary>What is the advantage over one column for each name?</summary>

Few numbers for each name, even if there are thousands. And names that act alike get similar rows, so that what is learned about one helps the other.

</details>
