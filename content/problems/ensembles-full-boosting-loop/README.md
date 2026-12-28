---
name: ensembles-full-boosting-loop
title: Each tree mends the last ones
tags: [machine-learning, ensembles, gradient-boosting]
difficulty: Intermediate
---

## Statement

Now the trees work together. Gradient boosting begins with the most modest prediction there is, the mean of all targets. Then it adds trees, one after the other. Each is small, it learns [what is still missing](ensembles-gradient-boosting-negative-gradient), and only a part of what it says is added: its predictions are multiplied by the learning rate $\eta$.

$$f_0 = \bar{y}, \qquad f_k(x) = f_{k-1}(x) + \eta \cdot \text{tree}_k(x)$$

Write two functions.

`train_gradient_boosting(input, targets, n_trees, max_depth, learning_rate)` returns the pair `(initial_prediction, trees)`: the mean as a `float`, and the list of trees in the order in which they were grown.

`predict_gradient_boosting(initial_prediction, trees, learning_rate, input)` returns the predictions for any rows, $(M,)$.

The starter brings `fit_tree_to_negative_gradient(input, targets, predictions, max_depth)` along, which grows a tree on `targets - predictions`, and `predict_regression_tree(tree, input)`.

### Example

The targets are the squares of 0 to 7. No tree here asks more than one question, and yet their sum comes near a curve.

```python
X = np.arange(8.0)[:, None]
y = X[:, 0] ** 2
for n in (0, 1, 3, 10, 50):
    start, trees = train_gradient_boosting(X, y, n, max_depth=1, learning_rate=0.5)
    print(n, predict_gradient_boosting(start, trees, 0.5, X).round(1))
```

```text output
0 [17.5 17.5 17.5 17.5 17.5 17.5 17.5 17.5]
1 [11.8 11.8 11.8 11.8 11.8 27.1 27.1 27.1]
3 [ 5.4  5.4  5.4 11.4 11.4 26.8 37.  37. ]
10 [ 1.2  1.2  3.7  9.7 12.3 26.9 37.2 47.8]
50 [ 0.2  1.   3.6  9.5 15.5 25.5 35.9 48.8]
```

### Rules

- The loss is the squared error. Each tree sees the predictions as they are after all trees before it.
- `n_trees` can be 0. Then the list is empty, and the prediction is the mean everywhere.
- `targets` are not changed.

### Hints

<details>
<summary>Hint 1: what has to be remembered</summary>

Between two rounds you need the predictions for all training rows. They start as an array that holds the mean $N$ times.

</details>

<details>
<summary>Hint 2: one round</summary>

A round does three things: grow a tree on what is missing, add its part to the predictions, and put the tree in the list. In which order do they have to come?

</details>

<details>
<summary>Hint 3: new rows</summary>

For new rows there are no targets. What is left is the same sum: the mean, and from each tree its part. With which learning rate?

</details>

## Theory

### Why only a part of each tree

Say a tree could predict perfectly what is missing. With the learning rate $\eta$, the share $1 - \eta$ of it remains. After $k$ trees it is $(1 - \eta)^k$: with $\eta = 0.1$, about a tenth is left after 22 trees and a hundredth after 44.

This looks like a waste, since with $\eta = 1$ one tree would do. But a real tree also follows noise. With small steps, no single tree decides much, and later ones, which see the data differently, can correct it. In practice, many small steps predict new rows better than a few large ones. The price is time. That is why the learning rate and the number of trees are always chosen together.

### The opposite of a forest

A [forest](ensembles-bagging) takes deep trees that each know too much, and averages their accidents away. More trees never harm it. Boosting takes shallow trees that each know too little, and adds them up. It has no such safety: with enough trees it also learns the noise, and the error on new rows begins to rise again. So one watches that error and stops in time.

## Explanation

The learning rate stands in two places, in the training and in the prediction, and it has to be the same one. If the training forgets it, the later trees learn corrections for predictions that nobody will ever make.

`predictions = predictions + ...` makes a new array in each round. With `+=` the array is changed in place. This also works here, since `np.full` has made it for this function alone, but not if you began with `targets.copy()` in mind and forgot the copy.

This is what `GradientBoostingRegressor` of scikit-learn computes with its default loss. XGBoost and LightGBM keep the loop and change how a tree is grown: they use the [second derivative](ensembles-newton-leaf-weights) as well, and find the questions faster.

## Afterwards

<details>
<summary>How does gradient boosting make a prediction for a new row?</summary>

It starts with the mean of the training targets and adds, from each tree, its prediction times the learning rate.

</details>

<details>
<summary>What does a smaller learning rate need, and what does it bring?</summary>

More trees, and so more time. In return no single tree decides much, and the result usually predicts new rows better.

</details>

<details>
<summary>What happens with too many trees in a forest, and what in boosting?</summary>

In a forest nothing, beyond the time they take. In boosting the later trees learn the noise, and the error on new rows rises again.

</details>
