---
name: math-correlation-matrix
title: Two columns that say the same thing
tags: [math, statistics, correlation, feature-selection]
difficulty: Intermediate
---

## Statement

A table with 200 features often holds the same information twice: a size in centimeters and in inches, or a price with and without tax. Such twins make the weights of a linear model unstable, and they cost time. To find them, one compares all columns with all others:

$$r_{ij} = \frac{\sum_n (x_{ni} - \mu_i)(x_{nj} - \mu_j)}{\sqrt{\sum_n (x_{ni} - \mu_i)^2}\; \sqrt{\sum_n (x_{nj} - \mu_j)^2}}$$

This is the [correlation](math-expectation-variance-covariance) of the columns $i$ and $j$. With 200 columns there are 19,900 pairs, but a single matrix product holds them all.

Write two functions. `X` is $(N, D)$ with an example in each row.

`correlation_matrix(X)` returns all $r_{ij}$, $(D, D)$.

`twins(X, limit=0.95)` returns the pairs `(i, j)` with $i < j$ and $|r_{ij}| \ge$ `limit`, as a list of tuples of `int`.

### Example

The third column is the first one in other units, with small errors. The fourth one is what is left of 100, so it falls exactly as the second one rises.

```python
X = np.array([
    [150.0, 60.0, 59.1, 40.0],
    [160.0, 48.0, 62.9, 52.0],
    [170.0, 75.0, 66.9, 25.0],
    [180.0, 66.0, 70.8, 34.0],
])
print(correlation_matrix(X).round(3))
print(twins(X))
```

```text output
[[ 1.     0.513  1.    -0.513]
 [ 0.513  1.     0.52  -1.   ]
 [ 1.     0.52   1.    -0.52 ]
 [-0.513 -1.    -0.52   1.   ]]
[(0, 2), (1, 3)]
```

### Rules

- A column in which all values are equal has no correlation. Return 0 for it with every other column.
- The diagonal is exactly 1, for all columns.
- The pairs come in the order of `i`, then of `j`.
- No loop over pairs of columns, and neither `np.corrcoef` nor `np.cov`.
- `X` is not changed. There is no warning about a division by 0.

### Hints

<details>
<summary>Hint 1: every column on its own first</summary>

The formula divides by one number for column $i$ and one for column $j$. What can you do to each column in advance, so that nothing is left but a dot product?

</details>

<details>
<summary>Hint 2: a constant column</summary>

After subtracting the mean, it is zero everywhere. By which number can you divide it so that it stays zero?

</details>

<details>
<summary>Hint 3: each pair once</summary>

The matrix is symmetric. `np.triu(…, k=1)` keeps only what lies above the diagonal.

</details>

## Theory

### From pairs of columns to one product

Subtract the mean from each column and divide it by its length. Call the result $Z$. Each column of $Z$ has length 1, and

$$r_{ij} = \sum_n z_{ni}\, z_{nj} = (Z^\top Z)_{ij}$$

So a table of cosines, as in [the search for the most similar vector](linear-algebra-cosine-similarity), only between columns and after centering. The covariance matrix is the same product without the division by the lengths.

## Explanation

A negative correlation of $-1$ says as much as one of $+1$: the fourth column can be computed from the second one. That is why the absolute value counts.

Which one of two twins does one remove? For a prediction it hardly matters. One keeps the one that is easier to measure or to explain. With three columns that belong together, one must not remove all of them, so one goes through the pairs and drops a column only if its partner is still there.

This finds only twins. If a column is the sum of three others, each single correlation can be moderate, and the information is still there twice. [The rank](math-rank-and-nullity) shows such cases.

A random correlation is a danger in the other direction. With 20 rows and 200 columns of pure noise, among the 19,900 pairs there are always some with a correlation above 0.7.

`np.corrcoef(X, rowvar=False)` gives the same matrix, with `nan` for constant columns. Without `rowvar=False`, it compares the rows, a frequent mistake.

## Afterwards

<details>
<summary>How do you compute all correlations between the columns of a table at once?</summary>

Center each column, divide it by its length, and multiply the transposed table with the table.

</details>

<details>
<summary>Why does one look at the absolute value when searching for columns that say the same?</summary>

A correlation of $-1$ means that one column can be computed from the other as well.

</details>

<details>
<summary>You test the correlation of thousands of pairs of random columns with few rows. What do you find?</summary>

Some large correlations, by chance alone.

</details>
