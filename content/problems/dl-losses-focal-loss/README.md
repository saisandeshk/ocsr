---
name: dl-losses-focal-loss
title: A hundred thousand solved cases drown a hundred hard ones (focal loss)
tags: [deep-learning, loss, imbalanced-data, detection]
difficulty: Intermediate
---

## Statement

A detector looks at 100,000 places of a picture, and at a hundred of them there is something. It has learned quickly that sky is sky, and is right about it with a probability of 98%. Each of these places costs next to nothing, but there are so many that together they make up nearly the whole loss. The training goes on polishing the sky.

The *focal loss* turns down every case that is already solved. Let $p$ be the probability that the model gives to the *right* answer, whichever that is. Then the loss of one case is

$$-(1 - p)^\gamma \ln p$$

With $\gamma = 0$ this is the [usual loss for yes or no](dl-core-binary-cross-entropy-loss). With $\gamma = 2$, a case with $p = 0.9$ counts a hundred times less.

The model gives a score $z$ for "yes", and the probability of "yes" is $\sigma(z) = \frac{1}{1 + e^{-z}}$. `logits` holds the scores and `labels` the truth, 1 or 0, both in the same shape.

- `focal_loss(logits, labels, gamma=2.0)` returns the mean over all cases, as a `float`.
- `focal_gradient(logits, labels, gamma=2.0)` returns the gradient of this mean with respect to each score, in the shape of `logits`. For a single case with the label 1, it is

$$\frac{\partial L}{\partial z} = -(1 - p)^\gamma\, \big( (1 - p) - \gamma\, p \ln p \big)$$

and for the label 0 it has the opposite sign.

### Example

100,000 places without anything, and 100 with something that the model does not see well yet. Which share of the loss comes from the empty ones? After that, the gradient of three cases with the label 1: one that is solved, one that is open and one that is wrong.

```python
rng = np.random.default_rng(0)
empty, found = rng.normal(-4, 1, 100_000), rng.normal(-1, 1, 100)
for gamma in (0.0, 1.0, 2.0, 5.0):
    a = 100_000 * focal_loss(empty, np.zeros(100_000), gamma)
    b = 100 * focal_loss(found, np.ones(100), gamma)
    print(f"gamma {gamma}: {a / (a + b):.0%}")
print("pull:", *focal_gradient(np.array([3.0, 0.0, -3.0]), np.ones(3)).round(4))
```

```text output
gamma 0.0: 95%
gamma 1.0: 64%
gamma 2.0: 23%
gamma 5.0: 1%
pull: -0.0001 -0.0994 -0.3756
```

### Rules

- Scores may be as large as 1000 in either direction. The results stay finite and exact, without a warning: with the label 1, a score of $-1000$ costs 1000.
- The labels may be whole numbers.
- No loops, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one case instead of two</summary>

For the label 0, the right answer has the probability $1 - \sigma(z) = \sigma(-z)$. So with a sign in front of the score, both labels follow the same formula.

</details>

<details>
<summary>Hint 2: logarithms that do not overflow</summary>

$\ln \sigma(s) = -\ln(1 + e^{-s})$, and `np.logaddexp(0, -s)` computes $\ln(e^0 + e^{-s})$ for every $s$. How do you get $\ln(1 - p)$ in the same way?

</details>

<details>
<summary>Hint 3: a power from a logarithm</summary>

$(1 - p)^\gamma = e^{\gamma \ln (1 - p)}$.

</details>

## Theory

### What the factor does

| $p$ of the right answer | $-\ln p$ | with $\gamma = 2$ | times less |
| --- | --- | --- | --- |
| 0.1 | 2.303 | 1.865 | 1.2 |
| 0.5 | 0.693 | 0.173 | 4 |
| 0.9 | 0.105 | 0.00105 | 100 |
| 0.968 | 0.0325 | 0.0000333 | 1000 |

A case that the model gets badly wrong keeps its loss. A solved one loses it, and the more so the better it is solved.

### The gradient

Let $s$ be the score with its sign, so that $p = \sigma(s)$ and $\frac{dp}{ds} = p (1 - p)$. The product rule gives

$$\frac{d}{dp} \Big( -(1 - p)^\gamma \ln p \Big) = \gamma (1 - p)^{\gamma - 1} \ln p - \frac{(1 - p)^\gamma}{p}$$

Times $p (1 - p)$, this is

$$-(1 - p)^\gamma \Big( (1 - p) - \gamma\, p \ln p \Big)$$

With $\gamma = 0$, only $-(1 - p)$ is left, the well-known "prediction minus truth".

## Explanation

The factor is part of the loss, so it has a slope of its own, and the gradient has two terms. If one takes the factor for a fixed weight, the second one is missing. The training still works, but it no longer goes down the loss that is on the screen.

Whoever computes $p$ first and then `np.log(p)` gets $-\infty$ for a score of $-1000$. Cutting $p$ off at $10^{-7}$ hides that, and has a price: below the cut, the loss is constant and the worst cases have no gradient at all.

The paper divides the sum by the number of places *with* something, not by all of them. Otherwise the loss would shrink with every empty place that is added. It also uses a weight for each class, as in [the weighted loss](classification-weighted-bce). There is an important difference. A class weight turns up everything rare, hard or not. The focal factor turns down everything that is solved, whatever its class.

At the start, a network says 0.5 everywhere, and 100,000 empty places drown the rest even with this loss. So one sets the bias of the last layer such that it begins with a probability of 1% for "yes".

The probabilities of a model that was trained like this are too close to 0.5, because the factor takes away the reward for being sure. If you need honest probabilities, [calibrate them](evaluation-calibration).

## Afterwards

<details>
<summary>What does the factor $(1 - p)^\gamma$ of the focal loss do, and what is $p$?</summary>

$p$ is the probability that the model gives to the right answer. The factor makes the loss of cases that are already solved very small, so that the hard ones decide the training.

</details>

<details>
<summary>How does the focal loss differ from a weight for the rare class?</summary>

The weight depends on the class, the focal factor on how well the single case is solved. A solved case of the rare class is turned down as well.

</details>

<details>
<summary>How much less does a case with $p = 0.9$ cost for $\gamma = 2$?</summary>

A hundred times less, since $(1 - 0.9)^2 = 0.01$.

</details>
