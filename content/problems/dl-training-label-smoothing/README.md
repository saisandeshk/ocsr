---
name: dl-training-label-smoothing
title: "Label smoothing: never quite sure"
tags: [deep-learning, regularization, losses]
difficulty: Intermediate
---

## Statement

With the usual loss, a classifier is never done. A probability of 0.99 for the right class still costs something, so its scores keep growing, and it ends up very sure of everything, its mistakes included. Label smoothing sets a goal that can be reached: a small share $s$ of the probability is spread evenly over all $K$ classes.

**The labels.** `smooth_labels(one_hot, smoothing, num_classes)` takes labels of shape `(..., num_classes)` with a 1 at the right class and 0 elsewhere, and returns the same shape:

$$t = (1 - s) \cdot \text{one\_hot} + \frac{s}{K}$$

**The loss.** `smoothed_loss(logits, labels, smoothing)` takes the scores `logits`, `(N, K)`, and the right classes as whole numbers, `(N,)`. It returns the mean over the $N$ examples of the cross-entropy with the smoothed labels:

$$L = -\sum_{k=1}^{K} t_k \log p_k \qquad p = \operatorname{softmax}(\text{logits})$$

### Example

A share of 0.3 for three classes gives each of them 0.1. Below, the score of the right class grows from 0 to 100. The loss falls at first. Then the network is too sure, and the loss rises.

```python
print(smooth_labels(np.array([0, 1, 0]), 0.3, 3).round(3))
for score in (0, 2, 4, 100):
    logits = np.array([[0.0, score, 0.0]])
    print(score, round(smoothed_loss(logits, np.array([1]), 0.3), 3))
```

```text output
[0.1 0.8 0.1]
0 1.099
2 0.64
4 0.836
100 20.0
```

### Rules

- With `smoothing=0` you get the labels as they are, and the usual cross-entropy.
- Scores may be large. The loss stays finite and nothing overflows, so work with $\log p$ and never form $p$ first.
- `smoothed_loss` returns a `float`. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the logarithm of a softmax</summary>

$\log p_k = x_k - \log \sum_j e^{x_j}$. The sum overflows for a score of 1000. You have met the remedy in [softmax](dl-activation-softmax): what changes if you subtract the largest score of a row from all of its scores?

</details>

<details>
<summary>Hint 2: from classes to rows</summary>

`np.eye(K)` has the labels for all classes as its rows. What do you get if you index it with an array of classes?

</details>

<details>
<summary>Hint 3: two parts</summary>

Put the formula for $t$ into the loss and split the sum. One part needs only the right class, the other only the mean of $\log p$ over all classes. You can build on `smooth_labels`, or use this.

</details>

## Theory

### Where the scores stop growing

A cross-entropy is lowest when the probabilities equal the labels. For the right class that is $1 - s + s/K$, and for every other $s/K$. The distance between two scores is the logarithm of the ratio of their probabilities, so at the best point the right score lies above the others by

$$\log \frac{1 - s + s/K}{s/K}$$

For $s = 0.1$ and 1000 classes that is about 9.1. Without smoothing the denominator is 0, and the best distance is infinite: the scores grow for as long as you train.

## Explanation

The logarithm of the softmax is computed in one go. Subtracting the largest score first makes every exponent at most 0. Computing `p` and then its logarithm fails as soon as a probability rounds to 0: with smoothing every class has a share in the loss, so the infinity cannot hide behind a label of 0.

The right class gets a part of the share as well: $1 - s + s/K$, not $1 - s$. If you spread $s$ only over the wrong classes, by $s / (K - 1)$ each, you get a different convention. It is used too, and one more reason why losses from two programs may differ.

`torch.nn.functional.cross_entropy(logits, labels, label_smoothing=0.1)` computes what you wrote. A loss with smoothing never gets to 0. Its lowest value is the entropy of the smoothed labels, so do not compare it with a loss without.

## Afterwards

<details>
<summary>What does label smoothing change about the scores that a classifier learns?</summary>

The best distance between the right score and the others becomes finite. Without smoothing, a larger distance always gives a lower loss.

</details>

<details>
<summary>With smoothing 0.1 and 10 classes, which label does the right class get?</summary>

$0.9 + 0.1/10 = 0.91$. All others get 0.01.

</details>

<details>
<summary>Why can the loss with smoothing not reach 0?</summary>

Its lowest value is the entropy of the smoothed labels, which is above 0 because they are spread over several classes.

</details>
