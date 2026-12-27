---
name: math-joint-distributions-independence
title: Does the answer depend on the group?
tags: [math, probability, statistics]
difficulty: Intermediate
---

## Statement

A shop shows its visitors one of two pages, and counts who buys. Of the 200 who saw the first one, 30 bought. Of the 100 who saw the second, 20. Does it matter which page one sees? If it does not, buying and page are *independent*, and then every entry of the table can be told from its margins alone:

$$P(i, j) = P(i)\, P(j) \quad\Longrightarrow\quad e_{ij} = \frac{(\text{sum of row } i) \cdot (\text{sum of column } j)}{\text{sum of all}}$$

Real counts $n_{ij}$ never fit exactly. How far they are off is measured by

$$\chi^2 = \sum_{i,j} \frac{(n_{ij} - e_{ij})^2}{e_{ij}}$$

By chance alone, this *chi-square* comes to about $(R - 1)(C - 1)$ for a table with $R$ rows and $C$ columns.

Write two functions. `counts` is $(R, C)$.

`expected(counts)` returns the counts that one would expect if rows and columns were independent, $(R, C)$.

`chi_square(counts)` returns the pair: $\chi^2$ as a `float`, and $(R - 1)(C - 1)$ as an `int`.

### Example

If the page did not matter, one would expect 33.3 and 16.7 buyers. A chi-square of 1.2 is what chance gives as well, so nothing has been shown. In the second table, the same shares come from ten times as many people.

```python
counts = np.array([[30, 170], [20, 80]])
print(expected(counts).round(1))
value, by_chance = chi_square(counts)
print(round(value, 2), by_chance)
print(round(chi_square(10 * counts)[0], 2))
```

```text output
[[ 33.3 166.7]
 [ 16.7  83.3]]
1.2 1
12.0
```

### Rules

- No row and no column is all zeros. Single counts may be 0.
- No loops in Python, and nothing from `scipy`.
- `counts` is not changed.

### Hints

<details>
<summary>Hint 1: the margins</summary>

The table of expected counts has in row $i$ and column $j$ a product of one number for the row and one for the column. Which shapes do the two sums need, so that they give a whole table?

</details>

<details>
<summary>Hint 2: the difference</summary>

Both tables have the same shape. The formula works entry by entry, and then adds up.

</details>

## Theory

### Why it is divided by the expected count

A count that comes about by chance, with $e$ expected, scatters around $e$ with a standard deviation of about $\sqrt{e}$. So $(n - e)^2 / e$ is the squared distance, measured in standard deviations. An error of 10 is large where 5 were expected, and small where 1000 were.

### Why (R - 1)(C - 1) and not R times C

Each term would be about 1 by chance if all were free. But the expected counts have the same sums in all rows and columns as the real ones. In a $2 \times 2$ table with fixed margins, one number decides all others: one buyer more in the first row is one fewer in the second. So only one deviation is free. In general, one can fill in $(R-1)(C-1)$ numbers, and the last row and column follow.

## Explanation

With one free deviation, chance gives a value above 3.84 in 5% of the cases. The 1.2 of the example is nothing special. With ten times the counts the value is 12, and chance gives this in about 5 of 10,000 cases. So the same shares can mean nothing or a lot. The number of people decides.

The value does not say how *strong* the connection is, only how badly chance explains it. With millions of visitors, a difference of a tenth of a percent has a large chi-square, and may still be of no use.

The rule breaks down if expected counts are small. A common advice asks for at least 5 in each cell.

One more trap: the table of counts can be independent within each country and dependent in the sum of all countries, if the countries differ in both. And dependence is no proof that one thing causes the other, unless the pages were given out at random.

## Afterwards

<details>
<summary>When are the rows and the columns of a table of probabilities independent?</summary>

If each entry is the product of the sum of its row and the sum of its column.

</details>

<details>
<summary>How many people of row $i$ and column $j$ do you expect if the two are independent?</summary>

The sum of the row times the sum of the column, divided by the sum of all.

</details>

<details>
<summary>All counts of a table are multiplied by 10. What happens to its chi-square?</summary>

It is multiplied by 10. The same shares are stronger evidence if they come from more people.

</details>
