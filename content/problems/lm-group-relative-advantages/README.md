---
name: lm-group-relative-advantages
title: "GRPO: better than your siblings"
tags: [reinforcement-learning, grpo, llm]
difficulty: Advanced
---

## Statement

A model solves the same problem 8 times and gets 1 point for each right answer. Is a right answer a success? If all 8 are right, it is nothing special. If it is the only one, it is worth a lot. So what counts is how an answer compares with its siblings, the others for the same question. That is how GRPO works, the method behind DeepSeek-R1. It saves a second large model whose only task was to predict the points to be expected.

**The advantage.** `group_advantages(rewards, eps=1e-6)` takes the points `(P, G)`: one row for each question, `G` answers in it. Within each row, it subtracts the mean and divides by the standard deviation (the one that divides by $G$) plus `eps`.

**The careful step.** `clipped_surrogate_loss(ratio, advantage, clip_eps)` takes two arrays of the same shape. The ratio $\rho$ says how many times as likely the present model finds an answer as the model that wrote it. The result is a `float`:

$$L = -\,\text{mean}\left(\min\left(\rho A,\;\; \text{clip}(\rho,\, 1 - \epsilon,\, 1 + \epsilon)\, A\right)\right)$$

**Both together.** `grpo_loss(logp_new, logp_old, rewards, clip_eps)` returns this loss for the log-probabilities of the answers from both models, and their points, all `(P, G)`.

### Example

Two questions with four answers each. The first is hard: a single right answer, and it stands out. The second was solved by all, and nothing is to be learned from it. Below that is the loss for a good answer that has become more likely: at 1.5 times, it gains no more than at 1.2.

```python
rewards = np.array([[0.0, 0, 1, 0], [1, 1, 1, 1]])
print(group_advantages(rewards).round(2))
for ratio in (1.0, 1.1, 1.5):
    loss = clipped_surrogate_loss(np.array([ratio]), np.array([2.0]), 0.2)
    print(ratio, round(loss, 2))
```

```text output
[[-0.58 -0.58  1.73 -0.58]
 [ 0.    0.    0.    0.  ]]
1.0 -2.0
1.1 -2.2
1.5 -2.4
```

### Rules

- If all answers of a question have the same points, their advantages are exactly 0.
- The clip limits the reward for a step and never the punishment. For a bad answer that has become more likely, the full $\rho A$ counts.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: siblings only</summary>

Over which axis do mean and spread go, and how do they keep a shape that fits the points?

</details>

<details>
<summary>Hint 2: two candidates</summary>

Compute $\rho A$ and the version with the clipped ratio, both completely. Which of the two does the minimum take for a good answer with $\rho = 1.5$? And for a bad one?

</details>

<details>
<summary>Hint 3: a ratio from logarithms</summary>

You have $\log a$ and $\log b$ and need $a / b$, without computing the tiny numbers $a$ and $b$ themselves.

</details>

## Theory

### What the clip does to the gradient

The answers were written by an older version of the model, and what they teach is only valid near it. For a good answer, $A > 0$, the loss falls as $\rho$ grows, up to $1 + \epsilon$. Beyond that, the clipped candidate is the smaller one and does not depend on $\rho$ any more. The gradient is 0, and there is no incentive to go further in this step.

For a bad answer, $A < 0$, the same happens below $1 - \epsilon$. If such an answer has become **more** likely, then $\rho A$ is the smaller one, and its gradient pulls back with full strength. The minimum always takes the more pessimistic view.

## Explanation

`keepdims=True` keeps the mean as `(P, 1)`, so each row is compared with its own. With square arrays, a mean `(P,)` would fit too, and it would subtract the mean of the wrong question.

With equal points the numerator is 0, and `eps` prevents 0 divided by 0. Questions that are always or never solved therefore teach nothing. That is why the choice of the questions matters: they should be hard enough and not too hard.

Before GRPO, PPO was the usual way, with the same clipped loss. There, a model as large as the policy predicts how many points are to be expected, and the advantage is what lies above that. In GRPO, the mean of the siblings is this expectation. It has to be paid for with several answers to each question.

In the full method, a [penalty for leaving the reference](lm-kl-penalized-rewards) is added, and the loss is taken for each word, with the advantage of its answer.

## Afterwards

<details>
<summary>What does GRPO compare an answer with?</summary>

With the other answers to the same question: points minus the mean of the group, divided by the spread of the group.

</details>

<details>
<summary>All answers to a question are right. What does the model learn from it?</summary>

Nothing. All advantages are 0.

</details>

<details>
<summary>What does the clip prevent, and what does it not limit?</summary>

It ends the reward for making a good answer still more likely within one step. It does not limit the correction when a bad answer has become more likely.

</details>
