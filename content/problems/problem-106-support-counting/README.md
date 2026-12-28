---
name: problem-106-support-counting
title: A rule that sounds strong and says nothing (lift)
tags: [association-rules, probability]
difficulty: Beginner
---

## Statement

"80% of those who buy butter also buy bread." That sounds like a rule for the shelves. But if 90% of *all* customers buy bread, the butter buyers buy it less often than the others.

Three numbers describe a rule "who buys $A$ also buys $B$":

- **support**: the share of all baskets that hold $A$ and $B$.
- **confidence**: of the baskets with $A$, the share that also holds $B$.
- **lift**: the confidence divided by the share of all baskets that hold $B$.

$$\text{lift} = \frac{P(A \text{ and } B)}{P(A)\, P(B)}$$

A lift of 1 says that $A$ tells you nothing about $B$. Above 1 they go together, below 1 they avoid each other.

The baskets are a table `(N, d)` of zeros and ones, one row for each basket and one column for each item.

- `rule(baskets, left, right)` returns the three numbers as `(support, confidence, lift)`. `left` and `right` are lists of column numbers. A basket holds $A$ if it holds every item of `left`, and $B$ if it holds every item of `right`.
- `pair_lifts(baskets)` returns the lift for every pair of single items, `(d, d)`.

### Example

The columns are bread, butter, tea and lemon. "Butter, so bread" has the higher confidence, and a lift below 1. "Tea, so lemon" is the rule that says something.

```python
baskets = np.array([
    [1, 0, 1, 1], [1, 0, 1, 1], [1, 0, 1, 0], [1, 0, 0, 0], [1, 0, 0, 0],
    [1, 1, 0, 0], [1, 1, 0, 0], [1, 1, 0, 0], [1, 1, 0, 0], [0, 1, 0, 0],
])
print("butter, bread", np.round(rule(baskets, [1], [0]), 2))
print("tea, lemon   ", np.round(rule(baskets, [2], [3]), 2))
print(pair_lifts(baskets).round(2))
```

```text output
butter, bread [0.4  0.8  0.89]
tea, lemon    [0.2  0.67 3.33]
[[1.11 0.89 1.11 1.11]
 [0.89 2.   0.   0.  ]
 [1.11 0.   3.33 3.33]
 [1.11 0.   3.33 5.  ]]
```

### Rules

- The table can hold integers of any size or truth values. The results are the same.
- `pair_lifts` has no loop. On its diagonal, each item is paired with itself.
- Every item is in at least one basket, and so are all items of `left` together.

### Hints

<details>
<summary>Hint 1: one truth value per basket</summary>

Which baskets hold every item of `left`? Pick the columns first. What is then left to ask of each row?

</details>

<details>
<summary>Hint 2: counting all pairs at once</summary>

For two columns of zeros and ones, what is the sum of their products? Which operation computes this for every pair of columns?

</details>

<details>
<summary>Hint 3: the type of the table</summary>

What is `True + True` for you, and what does numpy make of it in a matrix product of truth values?

</details>

## Explanation

`B.T @ B` holds, at place $(i, j)$, in how many baskets $i$ and $j$ occur together. This is worth remembering: for a table of zeros and ones, a matrix product counts. The diagonal holds the single counts, and after the division by $N$ it is all one needs.

The trap is the type. For truth values, numpy's matrix product computes "is there any basket with both" and not "how many". For `int8`, the sums wrap around at 127. Converting the table to `float` first avoids both.

The matrix is symmetric: tea lifts lemon exactly as much as lemon lifts tea. The confidence is different in the two directions, 0.67 and 1 in the example. And no lift says what causes what.

A large lift from few baskets means little. Among thousands of pairs, some occur together two or three times by chance, and if the items are rare, this gives an enormous lift. So one asks for a minimum support first. [Finding all sets with enough support](problem-105-apriori-candidate-join) without trying them all is the next problem.

The logarithm of the lift is known in language processing as pointwise mutual information. There, the items are words, and the baskets are the windows around them.

## Afterwards

<details>
<summary>What does a lift of 1 say?</summary>

That one item tells nothing about the other: those who buy A buy B as often as everybody else.

</details>

<details>
<summary>Why can a rule with a confidence of 80% be worthless?</summary>

If 80% or more of all baskets hold the second item anyway.

</details>

<details>
<summary>How do you count for all pairs of items in how many baskets they occur together?</summary>

With the matrix product of the transposed table of zeros and ones with itself.

</details>
