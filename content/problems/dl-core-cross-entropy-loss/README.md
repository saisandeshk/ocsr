---
name: dl-core-cross-entropy-loss
title: How surprised is the network by the right answer?
tags: [deep-learning, losses]
difficulty: Intermediate
---

## Statement

A classifier returns one score for each class, a **logit**. The softmax turns the scores of a row into probabilities, and the loss looks at only one of them, the one of the right class $t$:

$$p_i = \frac{e^{z_i}}{\sum_j e^{z_j}} \qquad\qquad \ell = -\log p_t$$

If the network was sure and right, $p_t$ is near 1 and the loss near 0. The less it had expected the answer, the larger the loss, without a limit. Language models are trained with the same formula, with every token of the vocabulary as a class.

- `cross_entropy_forward(logits, target, reduction="mean")`: `logits` has the shape `(..., classes)`, and `target` has the shape `(...)` and holds the number of the right class for each row. It returns the mean over the rows, their `"sum"`, or with `"none"` the loss of each row, in the shape of `target`.
- `cross_entropy_backward(logits, target, reduction="mean", grad_output=1.0)` returns the gradient for the logits, in their shape. With `"none"`, `grad_output` may have one number for each row.

### Example

Two rows with three classes. The first is right and fairly sure. In the second the right class is the least likely one, and that costs about six times as much. The gradient says which scores have to grow: those with a minus.

```python
logits = np.array([[2.0, 1.0, 0.1], [0.5, 2.5, 0.3]])
target = np.array([0, 2])
print(cross_entropy_forward(logits, target, "none").round(2))
print(cross_entropy_backward(logits, target, "sum").round(2))
```

```text output
[0.42 2.42]
[[-0.34  0.24  0.1 ]
 [ 0.11  0.8  -0.91]]
```

### Rules

- Logits may be large. For `[1000, 0]` with the right class 1 the loss is 1000, not `inf`, and nothing is `nan`.
- The mean is over the rows. There is one loss for each of them, whatever the number of classes.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: do not go through the probability</summary>

Write $\log p_t$ without a fraction: the logarithm of a quotient is a difference. What is left of $\log e^{z_t}$?

</details>

<details>
<summary>Hint 2: large scores</summary>

You can subtract the same number from all scores of a row, and the probabilities stay as they are. Which number makes sure that no $e^{z}$ is too large?

</details>

<details>
<summary>Hint 3: the gradient</summary>

$\ell = -z_t + \log \sum_j e^{z_j}$. Take the slope of both parts for $z_i$. The second one is something that you know. The first is 0 for all classes but one.

</details>

## Theory

### Where the gradient comes from

From $\ell = -z_t + \log \sum_j e^{z_j}$ follows

$$\frac{\partial \ell}{\partial z_i} = p_i - [i = t]$$

$[i = t]$ is 1 for the right class and 0 for all others. So the right score is pushed up by what is missing to 1, and each wrong one is pushed down by the probability that it got. When the network is right and sure, all of them are nearly 0, and nothing changes any more. The gradients of a row add up to 0, because the probabilities add up to 1.

### Why both steps in one function

You could compute the softmax first and take the logarithm afterwards. For the scores `[1000, 0]`, $p_1$ is $e^{-1000}$. No float can hold that, so it becomes 0, and its logarithm $-\infty$. The gradient would be $1 / p_t$ from the logarithm times $p_t$ from the softmax, and here that is $\infty \cdot 0$. Together the two cancel on paper, before anything is computed.

## Explanation

After subtracting the maximum, the largest exponent is 0, so the sum lies between 1 and the number of classes, and its logarithm is harmless. `take_along_axis` picks the right class from each row, for any number of axes before the last. With two axes, `log_probs[np.arange(n), target]` does the same.

`grad_output` has one axis less than the logits. It gets a new last axis, so that each number applies to a whole row. Without that, `(n,)` would be stretched along the classes, or fail.

Before you train a classifier, look at its first loss. A network that knows nothing gives every class the same probability, and the loss is $\log(\text{classes})$: 2.3 for ten classes, 10.8 for the 50,257 tokens of GPT-2. If it starts much higher, it is sure of wrong things from the beginning, and the weights are too large.

`torch.nn.functional.cross_entropy` takes logits as well. Whoever passes it probabilities gets no error, only a network that learns slowly.

## Afterwards

<details>
<summary>What is the loss of an untrained classifier with ten classes, and why?</summary>

About $\log 10 \approx 2.3$. It gives each class the probability 1/10, and the loss is $-\log(1/10)$.

</details>

<details>
<summary>What is the gradient of the cross-entropy for the logits?</summary>

The probabilities, with 1 subtracted at the right class.

</details>

<details>
<summary>Why does the loss take logits and not probabilities?</summary>

The softmax of large scores gives probabilities that are rounded to 0, and their logarithm is $-\infty$. From the logits, the logarithm can be computed without ever forming them.

</details>
