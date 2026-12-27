---
name: lm-laplace-smoothing
title: What has never been seen is not impossible
tags: [language-models, probability]
difficulty: Beginner
---

## Statement

In a list of names, `q` was never followed by `z`. From the [counts](lm-bigram-counts) follows a probability of 0, and with it something absurd: a single name with a `qz` in it is impossible for the model, however ordinary the rest of it is, and its loss is infinite.

The remedy is old and still in use. Pretend that every pair was seen a little more often than it was, $\alpha$ times, and divide only then:

$$p_{ij} = \frac{c_{ij} + \alpha}{\sum_k (c_{ik} + \alpha)}$$

Write `smoothed_probabilities(counts, alpha=1.0)`. `counts` has the shape `(V, V)`, with the first symbol of a pair in the row. The result has the same shape, and every row adds up to 1.

### Example

The first row has seen four pairs, the second none. With $\alpha = 1$ the zero of the first row becomes a small probability, and the second row says that it does not know.

```python
counts = np.array([[3, 1, 0], [0, 0, 0], [0, 6, 0]])
print(smoothed_probabilities(counts).round(3))
```

```text output
[[0.571 0.286 0.143]
 [0.333 0.333 0.333]
 [0.111 0.778 0.111]]
```

### Rules

- `alpha` is above 0. It may be a fraction such as 0.01.
- `counts` holds whole numbers and is not changed.

### Hints

<details>
<summary>Hint 1: which sum?</summary>

A row holds everything that can come after one symbol. Which axis do you have to add up along, and what shape should the sum have, so that you can divide by it?

</details>

<details>
<summary>Hint 2: what you divide by</summary>

If every one of the $V$ counts of a row grows by $\alpha$, by how much does its sum grow?

</details>

## Theory

### What $\alpha$ does

With a tiny $\alpha$ the model believes its counts. With a huge one the counts drown, and every symbol gets nearly $1/V$. In between it trusts a row more, the more it has seen: a row with 10,000 pairs hardly notices an $\alpha$ of 1, and a row with three pairs is changed a lot by it. That is as it should be.

You choose $\alpha$ like any setting of a model: try several, and take the one with the lowest loss on words that were not counted.

### The same thing in a network

If you add a term to the loss that pulls all weights toward 0, the scores of a row become more alike, and the softmax of equal scores is a uniform distribution. Weight decay does for a network what $\alpha$ does for a table.

## Explanation

`sum(axis=1, keepdims=True)` has the shape `(V, 1)`, and each row is divided by its own sum. Without `keepdims` it has the shape `(V,)`. NumPy then lines it up with the columns, divides by the wrong sums, and does not complain, because a square table fits both ways. Add up the rows of the result: that shows it at once.

A row without any count would be $0/0$ without $\alpha$. With it, every symbol gets $1/V$.

For large contexts this method is too crude. If you look back two words among 50,000, nearly every row is empty, and all of them become uniform. Better methods fall back on a shorter context where the long one has seen nothing. Networks solve it in another way: similar contexts share what they have learned.

## Afterwards

<details>
<summary>Why does a language model made of counts need smoothing?</summary>

A pair that was never seen gets the probability 0. One such pair in a text makes the probability of the whole text 0 and its loss infinite.

</details>

<details>
<summary>You divide a square table by `table.sum(axis=1)` and nothing fails. Why is the result wrong?</summary>

The sum has the shape `(V,)` and is lined up with the columns. Row `i` is divided by the sums of all rows, each in its column. `keepdims=True` keeps it a column.

</details>
