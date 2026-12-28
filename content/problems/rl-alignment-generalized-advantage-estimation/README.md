---
name: rl-alignment-generalized-advantage-estimation
title: Which word earned the reward?
tags: [reinforcement-learning, alignment]
difficulty: Intermediate
---

## Statement

The reward for an answer comes once, at its end. But the answer has 300 tokens, and one of them was the mistake. A second model helps to find it, the *value model*. At each token, it predicts how much reward is still to come. If its prediction falls from 0.8 to 0.1 after a token, then this token was probably the mistake.

The *surprise* of token $t$ is what came, plus what is expected now, minus what was expected before:

$$\delta_t = r_t + \gamma V_{t+1} - V_t$$

A token may also be the cause of something that shows only later. So its *advantage* adds up all surprises from there on, each counting less than the one before:

$$A_t = \delta_t + (\gamma\lambda)\, \delta_{t+1} + (\gamma\lambda)^2\, \delta_{t+2} + \dots$$

This is *generalized advantage estimation*, GAE. Write `gae(rewards, values, last_value, gamma, lam)`.

- `rewards` and `values` are $(T,)$. `values[t]` is what the value model expected before token $t$.
- `last_value` is what it expects after the last token. If the answer is finished, that is 0. If the text was only cut off at the longest allowed length, it is a guess for the rest.
- Return two arrays $(T,)$: the advantages, and the *targets* $A_t + V_t$, which the value model is trained to predict from now on.

### Example

A wrong answer: no reward at any token. The value model notices the mistake at the third one. With $\lambda = 0$ only this token gets the blame, and with $\lambda = 1$ all of them share it.

```python
rewards = np.zeros(5)
values = np.array([0.7, 0.7, 0.8, 0.1, 0.1])
for lam in (0.0, 0.5, 0.95, 1.0):
    advantages, targets = gae(rewards, values, last_value=0.0, gamma=1.0, lam=lam)
    print(f"{lam:4}  {advantages.round(2)}")
```

```text output
 0.0  [ 0.   0.1 -0.7  0.  -0.1]
 0.5  [-0.13 -0.26 -0.73 -0.05 -0.1 ]
0.95  [-0.62 -0.65 -0.79 -0.1  -0.1 ]
 1.0  [-0.7 -0.7 -0.8 -0.1 -0.1]
```

### Rules

- `gamma` and `lam` lie between 0 and 1, both included.
- One pass over the tokens is enough. A test uses 200,000 of them.
- `rewards` may hold whole numbers. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the surprises first</summary>

For all $\delta_t$ at once, you need the values shifted by one place. What comes after the last one?

</details>

<details>
<summary>Hint 2: from the end</summary>

Write the sum for $A_t$ and the one for $A_{t+1}$ below each other. How does one get the first from the second?

</details>

## Theory

### Two ways to be wrong

With $\lambda = 1$, the sum collapses. Each $\gamma V_{t+1}$ cancels with the next $V$, and what is left is

$$A_t = r_t + \gamma r_{t+1} + \gamma^2 r_{t+2} + \dots - V_t$$

the reward that really came, minus what was expected. The value model is only a [baseline](rl-alignment-policy-gradient-loss) then. This is right on average, however bad the value model is. But it is noisy: every token gets the credit or the blame for all that happens after it.

With $\lambda = 0$, only the own surprise counts. That is precise if the value model is right, and wrong wherever it is wrong. At the start of the training, it knows nothing.

Everything in between trades one for the other. Usual values are $\lambda = 0.95$ and $\gamma = 1$. A $\gamma$ below 1 would say that a reward in 300 tokens is worth less than one right now, and there is no reason for that in a text.

### The recursion

The sum for $A_t$ is $\delta_t$, and after that everything has one more factor $\gamma\lambda$ than in the sum for $A_{t+1}$. So

$$A_t = \delta_t + \gamma\lambda\, A_{t+1}$$

Going backwards, each token takes one addition and one multiplication.

## Explanation

The value after the last token decides more than one would think. If a finished answer got a guess there, the model would be told that more reward is coming after the end, and would learn to end too early. If a text that was cut off got 0, it would be punished for something that it did not do.

In a batch, answers have different lengths. Then the end has to be found for each row, and the filler after it must not leak into the sum: it is the most common mistake in this function.

The targets use the old values. They are computed once, before the training on this batch begins, and stay fixed while both models learn from them.

Methods such as [GRPO](lm-group-relative-advantages) do without a value model. They compare whole answers with each other, and every token of an answer gets the same advantage. That saves a model as large as the one that is trained, and gives up the question which word it was.

## Afterwards

<details>
<summary>What does λ decide in generalized advantage estimation?</summary>

How far one trusts the value model. 0 uses only its next prediction: little noise, and wrong if the model is wrong. 1 uses the real rewards up to the end: right on average, with much noise.

</details>

<details>
<summary>Why does it matter whether an answer has ended or was cut off?</summary>

After an end, nothing more comes, so the last value is 0. After a cut, the rest is unknown, and the value model's guess stands for it.

</details>
