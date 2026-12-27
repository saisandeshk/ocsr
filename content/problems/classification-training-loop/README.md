---
name: classification-training-loop
title: Train a classifier
tags: [machine-learning, logistic-regression, gradient-descent]
difficulty: Intermediate
---

## Statement

All parts are there. Now they learn something together. Logistic regression starts with a model that knows nothing, looks at its probabilities, asks for the gradient, takes a step, and does this again and again.

Write `train_logistic_regression(input, target, lr, epochs)`. `input` has the shape $(N, D)$, and `target` is $(N,)$ with a 0 or a 1 for each example. Start with all weights and the bias at 0. In each epoch, take one step of gradient descent with *all* examples. Return `(weight, bias)` with the shapes $(1, D)$ and $(1,)$.

The starter brings your earlier work along:

| | |
| --- | --- |
| `linear(input, weight, bias)` | the scores, $(N, 1)$ |
| `sigmoid(z)` | the probabilities |
| `bce_gradient(input, p, target)` | the two gradients; `target` has to be $(N, 1)$ |
| `gd_step(weight, bias, grad_weight, grad_bias, lr)` | the new weights and the new bias |

### Example

Eight students, the hours they have worked, and whether they passed. Where the score is 0 the probability is one half: this is the border, at $-b/w$. It ends at 2.25 hours.

```python
hours = np.array([[0.5], [1.0], [1.5], [2.0], [2.5], [3.0], [3.5], [4.0]])
passed = np.array([0, 0, 0, 1, 0, 1, 1, 1])
for epochs in (100, 1000, 10000):
    weight, bias = train_logistic_regression(hours, passed, lr=0.5, epochs=epochs)
    print(epochs, weight.round(2), bias.round(2), (-bias / weight[0]).round(2))
```

```text output
100 [[1.5]] [-3.18] [2.12]
1000 [[2.53]] [-5.69] [2.25]
10000 [[2.56]] [-5.77] [2.25]
```

### Rules

- With 0 epochs, the weights and the bias are 0.
- `target` can hold whole numbers. Neither array is changed.

### Hints

<details>
<summary>Hint 1: four lines in the loop</summary>

Scores, probabilities, gradients, step. The result of each is what the next one needs.

</details>

<details>
<summary>Hint 2: mind the shape of the target</summary>

The probabilities have the shape $(N, 1)$, and the targets come as $(N,)$. What does NumPy make of their difference? Bring the targets into the right shape once, before the loop.

</details>

## Theory

### Why it always finds the same answer

The loss of logistic regression is a bowl, like that of linear regression: it is curved upwards in every direction, and it has no second valley in which the steps could get stuck. But there is no formula for its lowest point, since the weights stand inside the exponential. So one walks. With small enough steps, every start leads to the same place.

### Data that can be separated

Change one label in the example, so that all who worked more than 2.25 hours passed and nobody else did. Now there is a border without a mistake, and something odd happens. Twice as large a weight makes every probability a little better, three times as large even more. The best weight is infinite, and the training never ends: after 100,000 epochs it is 19 and still growing. This is one more reason for a [price on large weights](regularized-linear-models-ridge-regression). In scikit-learn, `LogisticRegression` has one unless you turn it off.

## Explanation

The trap is the shape. $(N, 1) - (N,)$ is a table of the shape $(N, N)$, and depending on what comes next, there is an error or, worse, a gradient that makes some sense. `target[:, None]` before the loop puts an end to it.

Zeros are a fine start here, because each weight has its own feature and gets its own gradient. In a network with a hidden layer, zeros would make all units of the layer equal forever.

Every epoch goes through all examples for a single step. With a million of them, one takes a step after each small batch: [stochastic gradient descent](dl-training-sgd). Libraries use neither for this problem but methods that also look at the curvature, and need some ten steps in place of thousands.

## Afterwards

<details>
<summary>What are the four steps in each round of training a logistic model?</summary>

Scores from the weights, probabilities from the scores, gradients from the probabilities and the truth, and a step against the gradients.

</details>

<details>
<summary>The classes can be separated without a mistake. What happens to the weights during the training?</summary>

They grow without end, because larger ones make every probability a little better. A price on large weights stops them.

</details>

<details>
<summary>Where is the border of a logistic model with one feature?</summary>

Where its score is 0 and the probability one half: at $x = -b / w$.

</details>
