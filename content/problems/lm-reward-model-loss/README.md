---
name: lm-reward-model-loss
title: "Learn a score from comparisons"
tags: [preferences, rlhf, loss, llm]
difficulty: Intermediate
---

## Statement

How good is this answer, from 1 to 10? People disagree with each other, and with themselves on the next day. Which of these two is better? That they can say. A reward model turns such comparisons into a score for a single answer. It gives both a number, and the larger the difference, the more certain it claims to be:

$$P(\text{chosen beats rejected}) = \sigma(r_c - r_r) = \frac{1}{1 + e^{-(r_c - r_r)}}$$

- `reward_model_loss(r_chosen, r_rejected)` returns the mean of $-\log P$ over all pairs, as a `float`.
- `reward_gradients(r_chosen, r_rejected)` returns the gradients of this loss with respect to both arrays, as `(grad_chosen, grad_rejected)`.
- `preference_accuracy(r_chosen, r_rejected)` returns the part of the pairs in which the chosen answer has the higher score, as a `float`.

Both arguments are arrays of shape `(N,)`.

### Example

Three pairs: one clearly right, one undecided and one clearly wrong. Look at the gradients. The pair that is right pulls hardly at all, and the wrong one pulls with full strength.

```python
chosen, rejected = np.array([6.0, 1.0, 0.0]), np.array([0.0, 1.0, 6.0])
print(round(reward_model_loss(chosen, rejected), 3))
print(reward_gradients(chosen, rejected)[0].round(3))
print(round(preference_accuracy(chosen, rejected), 3))
```

```text output
2.233
[-0.001 -0.167 -0.333]
0.333
```

### Rules

- The result is exact for differences in the thousands, in both directions. Nothing overflows, and no `inf` comes out.
- Equal scores are not a win.
- The gradient includes the mean: every pair has the weight $1/N$.

### Hints

<details>
<summary>Hint 1: one number for each pair</summary>

The loss depends on the two scores only through their difference $d$. What is $-\log \sigma(d)$, written as the logarithm of a sum?

</details>

<details>
<summary>Hint 2: a sum of exponentials</summary>

$1 = e^0$. NumPy has a function for $\log(e^a + e^b)$ that survives large numbers.

</details>

<details>
<summary>Hint 3: the gradient</summary>

The derivative of $\log(1 + e^{-d})$ with respect to $d$ is a familiar function. Which sign does it have, and how is the one for the rejected answer related to it?

</details>

## Theory

### The gradient is the surprise

With $L = \log(1 + e^{-d})$,

$$\frac{\partial L}{\partial d} = -\frac{e^{-d}}{1 + e^{-d}} = -(1 - \sigma(d))$$

This is the probability that the model had given to the wrong result. A pair that the model gets right with certainty has a gradient near 0. One that it gets wrong with certainty has -1. The gradient for the chosen score is $\partial L / \partial d$, and for the rejected one the same with the other sign: one goes up as much as the other goes down.

## Explanation

`np.logaddexp(0, -d)` is $\log(e^0 + e^{-d})$, and it computes with the larger exponent outside. If you compute $\sigma$ first and then the logarithm, you get $\log 0$ for a difference of -1000, where the right answer is 1000.

For the gradient, the sigmoid can be had the same way: $1 - \sigma(d) = \sigma(-d) = e^{-\log(1 + e^{d})}$.

Only differences count. If you add 7 to all scores, nothing changes, so a reward has no zero point. "This answer has 3 points" says nothing on its own, and scores for different questions cannot be compared without care.

In practice the reward model is a language model with one linear layer at the end that gives a single number at the last word. An accuracy of 65 to 75% on new pairs is normal. People do not agree more often than that either.

## Afterwards

<details>
<summary>How does a reward model learn a score, if people only give comparisons?</summary>

It gives both answers a score and takes the sigmoid of the difference as the probability of the choice. The loss is the negative logarithm of this probability.

</details>

<details>
<summary>What is the loss for two equal scores?</summary>

$\log 2 \approx 0.69$. This is also where the training starts, if the scores are random and small.

</details>

<details>
<summary>What does a pair teach that the model already gets right by a wide margin?</summary>

Next to nothing. The gradient is the probability that the model gave to the wrong result.

</details>
