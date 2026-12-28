---
name: rl-alignment-policy-gradient-loss
title: An answer is good if it beats the others
tags: [reinforcement-learning, alignment, gradients]
difficulty: Intermediate
---

## Statement

A model writes four answers to a question, and each one gets a reward. Training with *policy gradients* makes the good ones more likely: the higher the reward, the more it raises the log-probability of the answer. But what is a high reward? If the four get 90, 91, 92 and 92 points, all of them would be pushed up hard, although nothing is to be learned but a small difference.

So each reward is compared with a *baseline*, what one could have expected. A cheap and good one is the mean of the rewards of the *other* answers to the same question. The method is called REINFORCE with leave-one-out, or RLOO.

- `advantages(rewards)` gets the rewards of $G$ answers to one question, $(G,)$. For each answer, it returns its reward minus the mean reward of the others.
- `policy_gradient_loss(logprobs, written, rewards)` returns the loss as a `float`. `logprobs` is $(G, T)$ and holds the log-probability of each token of each answer. `written` is $(G, T)$ and `True` for the tokens that the model wrote itself. All others are part of the question, or filler. With $A_g$ as the advantage of answer $g$,

$$L = -\frac1G \sum_{g} A_g \sum_{t\ \text{written}} \log p_{g,t}$$

### Example

Three possible answers are equally likely and get 90, 91 and 92 points. In 2,000 batches of four, the step for the three goes in about the same direction on average, with the bare points and with the advantages. But with the points, single batches are off by twenty.

```python
def step(drawn, weight):
    """The gradient for the scores of three equally likely answers."""
    return np.mean(weight[:, None] * (np.eye(3)[drawn] - 1 / 3), axis=0)

drawn = np.random.default_rng(0).integers(0, 3, size=(2000, 4))
points = np.array([90.0, 91.0, 92.0])[drawn]
for weigh in (np.copy, advantages):
    steps = np.array([step(d, weigh(p)) for d, p in zip(drawn, points)])
    mean, spread = steps.mean(axis=0).round(1), steps.std(axis=0).round(1)
    print(f"{weigh.__name__:10}  mean {mean}  spread {spread}")
```

```text output
copy        mean [-0.5  0.3  0.2]  spread [21.  21.8 21.4]
advantages  mean [-0.3  0.   0.3]  spread [0.2 0.2 0.2]
```

### Rules

- $G$ is at least 2.
- What stands in `logprobs` where `written` is `False` must not matter, even if it is $-\infty$.
- The log-probabilities of an answer are added up, not averaged.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the mean of the others</summary>

The sum of all rewards minus your own is the sum of the others. How many are they?

</details>

<details>
<summary>Hint 2: nothing times infinity</summary>

`0 * -np.inf` is `nan`. So do not multiply with the mask. `np.where` puts another number in those places.

</details>

## Theory

### Why a baseline changes nothing on average

The step for an answer $k$ is its weight times the gradient of $\ln p_k$. Take the same weight $b$ for all answers. On average over the answers, this gives

$$\sum_k p_k\, b\, \nabla \ln p_k = b \sum_k \nabla p_k = b\, \nabla 1 = 0$$

The probabilities always add up to 1, so a weight that is the same for all pushes nowhere on average. In a single batch it does push, namely towards the answers that happened to be drawn. That is the noise which the example shows: with points around 90, it is a hundred times larger than the signal.

This holds for every baseline that does not depend on the answer itself. The mean of the others does not. That is why one's own reward is left out.

### And if it is not left out?

Then nothing bad happens here. The reward minus the mean of all $G$ is exactly $\frac{G-1}{G}$ times the advantage above. The direction stays, and the step is a little shorter. In [GRPO](lm-group-relative-advantages) it is done like that, and divided by the standard deviation too.

## Explanation

The value of this loss means nothing. The advantages add up to 0, so it hovers around 0 and does not fall while the model gets better. What one watches is the mean reward.

The advantages are plain numbers for the gradient. In PyTorch they are computed from the rewards, which have no gradient anyway. With a trained value model as a baseline, one has to write `advantages.detach()`, or the loss would also pull at that model.

Only tokens that the model wrote itself count. If the question were included, the model would learn to find some questions more likely, which nobody has asked for.

## Afterwards

<details>
<summary>Why may one subtract a baseline from the reward?</summary>

The probabilities add up to 1, so an equal push on all answers cancels on average. The direction stays right, and the noise gets much smaller.

</details>

<details>
<summary>What does the loss of a policy gradient say about the progress?</summary>

Nothing. It hovers around 0. The mean reward shows whether the model gets better.

</details>
