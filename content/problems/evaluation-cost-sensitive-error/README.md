---
name: evaluation-cost-sensitive-error
title: What a mistake costs
tags: [machine-learning, evaluation, decisions]
difficulty: Beginner
---

## Statement

A false alarm costs a phone call, a missed fraud 200 euros. Counting mistakes treats both alike. A *cost matrix* does not: in row $i$ and column $j$ stands what it costs to answer $j$ when the truth is $i$. Usually the diagonal is 0, because a right answer costs nothing.

```text
                 answer
               honest  fraud
truth  honest     0      5      a phone call for nothing
       fraud    200      5      missed / found, and the call
```

Write `cost_sensitive_error(y_true, y_pred, cost_matrix)`. `y_true` and `y_pred` are $(N,)$ and hold classes from 0 to $K - 1$, and the matrix is $(K, K)$. Return the mean cost for an example as a `float`.

### Example

Two models on ten payments with one fraud. The first is right nine times and misses it. The second is right only six times and is much cheaper.

```python
costs = np.array([[0.0, 5.0], [200.0, 5.0]])
truth = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 1])
lazy = np.zeros(10, dtype=int)
eager = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1])
print(cost_sensitive_error(truth, lazy, costs))
print(cost_sensitive_error(truth, eager, costs))
```

```text output
20.0
2.5
```

### Rules

- Without any example the cost is 0.
- Use no loop over the examples in Python.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one entry for each example</summary>

You want from the matrix the entry `[truth, answer]` of every example. NumPy pairs two arrays of indexes: `matrix[rows, columns]`.

</details>

<details>
<summary>Hint 2: which one is the row?</summary>

With a matrix that is the same in both directions, a swap would not show. Try it with the matrix above.

</details>

## Theory

### From costs to a threshold

If a model gives the probability $p$ for a fraud, you can choose the answer that is cheapest on average. With $C_{FP}$ as the price of a false alarm and $C_{FN}$ as that of a miss, and right answers free, raising the alarm costs $(1 - p)\, C_{FP}$ on average and staying silent $p\, C_{FN}$. The alarm is cheaper as soon as

$$p > \frac{C_{FP}}{C_{FP} + C_{FN}}$$

With 5 and 195 (the 5 for the call are due in both cases), this is 0.025. So one should call at a probability of 2.5%, not of 50%. The famous one half is right only if both mistakes cost the same.

This needs probabilities that [can be trusted](evaluation-calibration). If a model says 2% where 10% would be right, the best rule gives the wrong answers.

### With more than two answers

The same thought works for any matrix. For each possible answer, take the mean of its column, weighted with the probabilities of the classes, and choose the cheapest. One can add a column for "ask a person", which costs the same in every row. The model then hands over exactly the cases of which it is not sure enough.

## Explanation

`cost_matrix[y_true, y_pred]` reads one entry for each pair and has the shape $(N,)$. `cost_matrix[y_true][:, y_pred]` looks similar and gives a table $(N, N)$, whose mean is wrong.

With zeros on the diagonal and ones elsewhere, the mean cost is the share of mistakes. So the usual error rate is a special case, with the claim that all mistakes are equally bad. For most uses that is not what anybody would say if asked.

The numbers in the matrix come from people, not from data. Even rough ones, such as "a miss is about forty times as bad", are better than the claim that nobody noticed making.

## Afterwards

<details>
<summary>A false alarm costs 1 and a miss 9. From which probability on should you raise the alarm?</summary>

From $1 / (1 + 9) = 0.1$ on.

</details>

<details>
<summary>What does someone claim who judges a classifier by its share of right answers?</summary>

That all mistakes cost the same.

</details>
