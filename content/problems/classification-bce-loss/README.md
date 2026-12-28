---
name: classification-bce-loss
title: What it costs to be wrong
tags: [machine-learning, logistic-regression, loss]
difficulty: Beginner
---

## Statement

A model has said "rain, with a probability of 0.9", and it stays dry. How bad is that? The *binary cross-entropy* asks which probability the model gave to what really happened, here 0.1, and takes its negative logarithm. If it was sure and right, this is almost 0. The surer it was of the wrong thing, the faster the cost grows.

With $p$ as the predicted probability of a 1, and the truth $y$, which is 0 or 1:

$$-\frac{1}{N} \sum_{n=1}^{N} \Big( y_n \ln p_n + (1 - y_n) \ln(1 - p_n) \Big)$$

In each term, one of the two halves is 0. What is left is the logarithm of the probability of what happened.

Write `bce_loss(p, y)`, which returns this mean as a `float`. `p` and `y` have the same shape.

### Example

Rain on the first two days, dry on the third. A careful forecast, a good one, and one that is sure of the wrong thing once.

```python
rain = np.array([1.0, 1.0, 0.0])
for forecast in ([0.5, 0.5, 0.5], [0.9, 0.8, 0.1], [0.99, 0.99, 0.99]):
    print(forecast, round(bce_loss(np.array(forecast), rain), 3))
```

```text output
[0.5, 0.5, 0.5] 0.693
[0.9, 0.8, 0.1] 0.145
[0.99, 0.99, 0.99] 1.542
```

### Rules

- A probability of exactly 0 or 1 would lead to $\ln 0$. Keep $p$ between $10^{-12}$ and $1 - 10^{-12}$. So the result is always a finite number.
- `p` and `y` are not changed.

### Hints

<details>
<summary>Hint 1: a limit on both sides</summary>

`np.clip(p, low, high)` replaces what lies outside by the limits and returns a new array.

</details>

<details>
<summary>Hint 2: without a case for each</summary>

You need no `if` for $y = 0$ and $y = 1$. The formula switches the halves on and off by itself.

</details>

## Theory

### Why the logarithm

Ask how likely everything that happened is, if the model is right. For independent days, this is the product of the probabilities that it gave to what happened. A good model makes the product large. A product of thousands of numbers below 1 soon is 0 for a computer, so one takes the logarithm, which turns the product into a sum. With a minus sign, large becomes small, and there is a loss. Training with it means looking for the model under which the data are most likely.

### The yardstick

Whoever always says 0.5 pays $\ln 2 = 0.693$. A model above that would do better to say nothing. And whoever knows only that it rains on 10% of the days and always says 0.1 pays

$$-0.1 \ln 0.1 - 0.9 \ln 0.9 = 0.325$$

This is the number that a model has to beat here, not 0.693.

## Explanation

The clipping happens to a copy. If $p$ were 0 where $y$ is 1, the loss would be infinite, and so would be the mean over all rows, whatever the others did. With the limit, such a row costs $-\ln 10^{-12} = 27.6$, which is still very much.

In practice one goes one step back and computes the loss from the [score](classification-sigmoid) in place of the probability, with a formula that needs no limit. `torch.nn.BCEWithLogitsLoss` does this. The version with probabilities, `torch.nn.BCELoss`, stops the logarithm at $-100$.

Compared with the squared error of probabilities, this loss is merciless with false certainty. Being sure and wrong costs at most 1 there, and here there is no limit.

## Afterwards

<details>
<summary>What does the binary cross-entropy ask of a model, for one example?</summary>

Which probability it gave to what really happened. The loss is the negative logarithm of that.

</details>

<details>
<summary>A model has a loss of 0.69 on data with as many ones as zeros. What has it learned?</summary>

Nothing. This is $\ln 2$, the price of always saying one half.

</details>

<details>
<summary>Why is the logarithm of the probabilities added up, and not the probabilities multiplied?</summary>

A product of thousands of numbers below 1 becomes 0 in a computer. The logarithm turns it into a sum, and the best model stays the same.

</details>
