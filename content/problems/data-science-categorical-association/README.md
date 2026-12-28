---
name: data-science-categorical-association
title: Do two columns of words hang together?
tags: [statistics, data-exploration]
difficulty: Intermediate
---

## Statement

For two columns of numbers, there is the correlation. But "card" and "cash", or "phone" and "laptop", cannot be multiplied. What one can do is count: how often does each pair occur, and how often *would* it occur if the two columns had nothing to do with each other?

Write

- `count_pairs(a, b)`: the table of counts as an integer array. The rows stand for the different values of `a`, the columns for those of `b`, both in sorted order.
- `cramers_v(a, b)`: a number between 0 (nothing to do with each other) and 1 (one column gives the other one away).

If the columns were independent, the cell in row $i$ and column $j$ would hold

$$E_{ij} = \frac{(\text{sum of row } i) \cdot (\text{sum of column } j)}{N}$$

The distance between the counts $O$ and this expectation is measured by $\chi^2$, and scaled to the range from 0 to 1:

$$\chi^2 = \sum_{i,j} \frac{(O_{ij} - E_{ij})^2}{E_{ij}}, \qquad V = \sqrt{\frac{\chi^2}{N \cdot (\min(r, c) - 1)}}$$

where $r$ and $c$ are the numbers of rows and columns of the table.

### Example

Whoever pays with a card, tips on the machine. What the weather was does not matter.

```python
pay = np.array(["card", "card", "card", "cash", "cash", "card", "cash", "card"])
tip = np.array(["yes", "yes", "no", "no", "no", "yes", "no", "yes"])
sky = np.array(["sun", "rain", "sun", "sun", "rain", "rain", "sun", "sun"])
print(count_pairs(pay, tip))
print(round(cramers_v(pay, tip), 3), round(cramers_v(pay, sky), 3))
```

```text output
[[1 4]
 [3 0]]
0.775 0.067
```

### Rules

- `a` and `b` are arrays of the same length, with at least one row.
- If one of the two columns has a single value, it cannot say anything about the other: return `0.0`.
- No loop over the rows.

### Hints

<details>
<summary>Hint 1: from words to positions</summary>

`np.unique(a, return_inverse=True)` returns the sorted values, and for each row the position of its value. Two such positions say which cell a row belongs to.

</details>

<details>
<summary>Hint 2: counting into a table</summary>

`table[i, j] += 1` with arrays `i` and `j` counts each cell only once, however often it occurs. `np.add.at(table, (i, j), 1)` counts every row.

</details>

<details>
<summary>Hint 3: all expectations at once</summary>

The product of each row sum with each column sum is a table: `np.outer`.

</details>

## Theory

### Where the expectation comes from

Say that 5 of 8 people pay with a card, and 4 of 8 tip. If the one had nothing to do with the other, the probability of both would be the product: $\frac58 \cdot \frac48$. Of 8 people, that makes $8 \cdot \frac58 \cdot \frac48 = 2.5$. In fact, there are 4.

A cell that is off by 3 is remarkable if 2 were expected, and normal if 1,000 were. That is why the squared distance is divided by $E$.

### Why the scale

$\chi^2$ grows with the number of rows: twice the same data gives twice the value. Divided by $N$, this is gone. What is left is at most $\min(r, c) - 1$, and reaches it exactly if each value of the column with more values goes with a single value of the other. So $V = 1$ means that one column can be computed from the other.

## Explanation

A column with $V$ close to 1 to the target deserves a second look. It may be a very good feature, or a [leak](math-data-leakage).

$V$ does not say in which direction the relation goes, and it does not say which cells cause it. For that, look at the table, best as shares of each row.

With few rows and many categories, $V$ is too large by chance: a column of customer numbers has $V = 1$ with everything. Shuffle one of the columns and compute it again. If the value hardly falls, it meant nothing.

## Afterwards

<details>
<summary>What does Cramér's V compare the counts with?</summary>

With the counts that one would expect if the columns were independent: row sum times column sum by the number of rows.

</details>

<details>
<summary>A column of customer numbers has V = 1 with the target. Is it a good feature?</summary>

No. Each number occurs once or twice, so it goes with a single value of the target by chance. For new customers, it says nothing.

</details>
