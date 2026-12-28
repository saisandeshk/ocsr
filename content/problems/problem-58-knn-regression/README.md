---
name: problem-58-knn-regression
title: The closer neighbor counts more
tags: [regression, nearest-neighbors]
difficulty: Beginner
---

## Statement

What is an apartment worth? Look at the $k$ most similar ones that were sold, and take the mean of their prices. That treats the twin next door like the fifth-best match three streets away. It is better to weigh each neighbor by its closeness, with one divided by its distance $d_i$:

$$\hat{y} = \frac{\sum_i y_i / d_i}{\sum_i 1 / d_i}$$

The sums go over the $k$ closest examples. Write `knn_predict(X, y, queries, k)`. `X` is `(N, d)`, `y` is `(N,)`, `queries` is `(Q, d)`, and the result is `(Q,)`.

The formula breaks at the best possible place: when the query was seen before, the distance is 0. Then the answer is known, and it is the mean of the `y` of all neighbors at distance 0.

### Example

Prices at the places 0, 1 and 3. The query 1.0 is one of the examples and gets its price. The query 2.0 lies in the middle between 1 and 3 and gets their mean. At 1.6, the example at 1 is closer and pulls harder.

```python
X = np.array([[0.0], [1.0], [3.0]])
y = np.array([10.0, 20.0, 40.0])
print(knn_predict(X, y, np.array([[1.0], [2.0], [1.6]]), k=2))
```

```text output
[20. 30. 26.]
```

### Rules

- The distance is the root of the summed squares of the differences. If two examples are equally far away, the one with the smaller row number counts as closer.
- No `nan`, and no warning of NumPy about a division. No loop over the queries.

### Hints

<details>
<summary>Hint 1: two kinds of rows</summary>

Work out for every query whether one of its neighbors has the distance 0. For those queries, which weights would give the wanted mean?

</details>

<details>
<summary>Hint 2: a division that never sees a 0</summary>

`np.where` computes both sides for all entries, so `1 / d` warns even where you do not use it. What can you put in the place of the zeros before you divide?

</details>

## Explanation

Both cases are the same formula with other weights. If a neighbor has the distance 0, the weights are 1 for all such neighbors and 0 for the rest. Otherwise they are $1/d$. So the choice is made in the weights, and the weighted mean stands there once.

A common way out is `1 / (d + 1e-9)`. It works most of the time, and the small number is a hidden unit of length: if the distances themselves are around $10^{-9}$, it changes the result, and at a distance of 0 the answer is only nearly right.

Weighted by closeness, the prediction runs smoothly through all examples. With the plain mean it jumps whenever another example becomes one of the $k$ closest. The price: a single wrong value is always believed at its own place, whatever $k$ is.

So never test such a model on the examples that it holds. Each one finds itself at the distance 0, and the error is exactly 0.

A mean always lies between the smallest and the largest of its values. Outside of the examples, the model cannot continue a trend: if the largest apartment that was ever sold had 120 square meters, it says nearly the same for 150 as for 500.

In scikit-learn this is `KNeighborsRegressor(weights="distance")`, with the same rule for a distance of 0.

## Afterwards

<details>
<summary>What goes wrong with the weights 1/d if a query was seen before?</summary>

The distance is 0, and the weight infinite. The value of that example is the answer.

</details>

<details>
<summary>Why is the error of this model on its own examples 0, and what does it say?</summary>

Each example finds itself at the distance 0. It says nothing about new points.

</details>

<details>
<summary>What can a mean over neighbors never do?</summary>

Go beyond the values that it has seen. Outside of the examples it cannot continue a trend.

</details>
