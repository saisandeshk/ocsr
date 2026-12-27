---
name: dl-core-binary-cross-entropy-loss
title: The loss for yes or no
tags: [deep-learning, losses]
difficulty: Intermediate
---

## Statement

Is this mail spam? Is there a dog in this picture? A network answers such a question with one number $p$ between 0 and 1, the probability of yes. The answer $t$ is 1 or 0. The loss is the negative logarithm of the probability that the network gave to what was true:

$$\ell = \begin{cases} -\log p & t = 1 \\ -\log (1 - p) & t = 0 \end{cases} \qquad = \; -t \log p - (1 - t) \log (1 - p)$$

Several questions about one picture are several such losses. That is the difference to [the choice among classes](dl-core-cross-entropy-loss), where the probabilities add up to 1 and only one class can be right.

- `bce_loss_forward(probs, target, reduction="mean")` returns the mean over all elements, their `"sum"`, or with `"none"` each loss, in the shape of `probs`.
- `bce_loss_backward(probs, target, reduction="mean", grad_output=1.0)` returns the gradient for `probs`, in their shape. With `"none"`, `grad_output` may have one number for each element.

What remains is a decision. If the network says exactly 0 and the truth is 1, the loss is infinite, and one such element ruins the mean of the whole batch. PyTorch puts a limit there, and so do you: no logarithm is smaller than $-100$, and in the gradient, $p (1 - p)$ counts as at least $10^{-12}$.

### Example

Sure and right, right with a little doubt, undecided, and sure of the wrong answer.

```python
probs, target = np.array([0.99, 0.2, 0.5, 0.01]), np.array([1, 0, 1, 1])
print(bce_loss_forward(probs, target, "none").round(2))
print(bce_loss_backward(probs, target, "sum").round(2))
```

```text output
[0.01 0.22 0.69 4.61]
[  -1.01    1.25   -2.   -100.  ]
```

### Rules

- No result is `inf` or `nan`, for any `probs` from 0 to 1, and there is no warning about a logarithm of 0.
- The mean is over all elements.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the slope of each part</summary>

The slope of $-\log p$ is $-1/p$. What is that of $-\log(1 - p)$? Take $t$ as given, and write both as one fraction.

</details>

<details>
<summary>Hint 2: the limit of the logarithm</summary>

`np.log(0)` gives $-\infty$ and a warning. Which number do you have to put in at least, so that the logarithm is not below $-100$? Is that a number that a float can hold?

</details>

<details>
<summary>Hint 3: one fraction</summary>

$-\frac{t}{p} + \frac{1 - t}{1 - p}$ has the common denominator $p(1 - p)$. What is left above it?

</details>

## Theory

### The gradient, and what the sigmoid does to it

Over a common denominator, the two parts become

$$\frac{\partial \ell}{\partial p} = \frac{p - t}{p (1 - p)}$$

Near 0 and 1 the denominator is tiny. The gradient for $p$ explodes when the network is sure and wrong, and that is what it should do: the answer has to move far.

Usually $p$ comes from a sigmoid, $p = \sigma(z)$, whose slope is $p (1 - p)$. The chain rule multiplies the two, the denominator cancels, and the gradient for $z$ is $p - t$: as simple as it is for the softmax. In numbers, however, a huge value times a tiny one has been computed. If $p$ was rounded to exactly 1, the slope of the sigmoid is 0, and nothing is learned from the worst mistakes.

## Explanation

`np.maximum(p, np.exp(-100))` before the logarithm sets the limit. $e^{-100}$ is about $4 \cdot 10^{-44}$, and a float with 64 bits can hold it. The same is done for $1 - p$.

A limit is a repair. The better way is to compute the loss from the logit $z$, without ever forming $p$. That is what `torch.nn.functional.binary_cross_entropy_with_logits` does, and it is what you should use for training. The version with probabilities is for cases where you are given probabilities.

If yes is rare, one time in a hundred, a network that always says no has a small loss. A weight for the rare answer, `grad_output` for the elements or `pos_weight` in PyTorch, makes a missed yes more expensive.

## Afterwards

<details>
<summary>When do you use a sigmoid for each class, and when a softmax over all of them?</summary>

A sigmoid for each when several can be true at once, such as the things in a picture. A softmax when exactly one is right.

</details>

<details>
<summary>What is the gradient of this loss for the logit in front of the sigmoid?</summary>

$p - t$. The $p(1-p)$ from the sigmoid cancels the denominator.

</details>

<details>
<summary>Why is the loss better computed from the logit than from the probability?</summary>

For a large logit the sigmoid is rounded to exactly 1 or 0. Its logarithm is then infinite or 0, and its slope 0, so the worst mistakes teach nothing.

</details>
