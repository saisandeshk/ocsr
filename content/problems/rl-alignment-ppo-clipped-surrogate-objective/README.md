---
name: rl-alignment-ppo-clipped-surrogate-objective
title: Where the clipped loss stops pulling
tags: [reinforcement-learning, alignment, gradients]
difficulty: Intermediate
---

## Statement

Answers are expensive. A model writes a batch of them, they are judged, and one wants to learn from them in more than one step. But after the first step, the model is no longer the one that wrote the answers. *PPO* measures how far it has moved with the ratio

$$\rho = \frac{\pi_{\text{new}}}{\pi_{\text{old}}} = e^{\ln \pi_{\text{new}} - \ln \pi_{\text{old}}}$$

and stops learning from an answer that has already moved far enough. For answers with the advantages $A$ and a limit $\epsilon$, the loss is

$$L = -\,\text{mean}\left(\min\left(\rho A,\;\; \text{clip}(\rho,\, 1 - \epsilon,\, 1 + \epsilon)\, A\right)\right)$$

A loss with a `min` and a `clip` is hard to read. Its gradient is much clearer: for every answer, it either pulls in full or not at all.

- `ppo_loss(logp_new, logp_old, advantage, eps=0.2)` returns $L$ as a `float`. All three arrays are $(n,)$.
- `ppo_gradient(logp_new, logp_old, advantage, eps=0.2)` returns the derivative of $L$ with respect to each entry of `logp_new`, $(n,)$.

### Example

Good and bad answers that have become less likely or more likely than they were. Where the gradient is 0, the loss has stopped pulling.

```python
for A in (1.0, -1.0):
    for ratio in (0.5, 0.9, 1.1, 1.5):
        new = np.array([np.log(ratio)])
        g = ppo_gradient(new, np.zeros(1), np.array([A]))[0]
        print(f"advantage {A:4}  ratio {ratio}  gradient {g:5.2f}")
```

```text output
advantage  1.0  ratio 0.5  gradient -0.50
advantage  1.0  ratio 0.9  gradient -0.90
advantage  1.0  ratio 1.1  gradient -1.10
advantage  1.0  ratio 1.5  gradient  0.00
advantage -1.0  ratio 0.5  gradient  0.00
advantage -1.0  ratio 0.9  gradient  0.90
advantage -1.0  ratio 1.1  gradient  1.10
advantage -1.0  ratio 1.5  gradient  1.50
```

### Rules

- `advantage` and `logp_old` are fixed numbers for the gradient.
- If a ratio is exactly $1 - \epsilon$ or $1 + \epsilon$, either gradient is fine.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which of the two is smaller</summary>

Where the ratio lies inside of the limits, both sides of the `min` are the same. Take a good answer ($A > 0$) with a ratio of 1.5: what are both sides, and which one wins? And with a ratio of 0.5?

</details>

<details>
<summary>Hint 2: two derivatives</summary>

If the clipped side wins, it is a constant, and its derivative is 0. If $\rho A$ wins, you need the derivative of $e^{x - c}$ with respect to $x$.

</details>

<details>
<summary>Hint 3: when nothing is left to do</summary>

There are two cases in which the loss is content. A good answer has become likelier than the upper limit, or a bad one has become less likely than the lower limit.

</details>

## Theory

### The four corners

| | ratio far below 1 | ratio far above 1 |
| --- | --- | --- |
| good answer | went the wrong way: full pull | far enough: no pull |
| bad answer | far enough: no pull | went the wrong way: full pull |

So the clip does not limit the ratio. It takes away the *reward* for going on in the right direction. An answer that has gone the wrong way, pushed there by the steps for other answers, is still pulled back with full force. If one clipped the ratio alone, without the `min`, it would be left where it is.

### Why the ratio is there

The answers were drawn from the old model. An answer that the new one gives twice as often should count twice in an average over the new one. That is $\rho$, *importance sampling*. At the very start, all ratios are 1, and the gradient is that of [policy gradients](rl-alignment-policy-gradient-loss).

The estimate gets bad when the two models drift apart: a few answers with huge ratios decide everything. That is why one wants to stay close.

## Explanation

The clip is no wall. A gradient of 0 only means that *this* answer pulls no more. The steps for other answers and the momentum of the optimizer can carry the ratio on to 2 or 3. So good implementations also watch the distance between the two models and end the round when it gets too large.

A number that is often logged is the share of answers outside of the limits. If it is near 0, the steps are so small that the clip does nothing. If it is above a third or so, the round has gone on for too long.

In a language model, the ratio is computed for each token, not for the whole answer. Over 300 tokens, small changes multiply, and the ratio of the whole would leave the limits at once.

## Afterwards

<details>
<summary>A good answer has become 1.5 times as likely, a bad one too. For which of them does PPO still have a gradient, with ε = 0.2?</summary>

For the bad one. It went the wrong way and is pulled back in full. The good one has gone far enough.

</details>

<details>
<summary>Does the clip in PPO keep the ratio between 1 - ε and 1 + ε?</summary>

No. It only stops pulling there. Other answers and momentum can carry the ratio further.

</details>
