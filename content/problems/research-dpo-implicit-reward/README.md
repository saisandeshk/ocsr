---
name: research-dpo-implicit-reward
title: As good as possible, within a distance
tags: [alignment, optimization, probability]
difficulty: Advanced
---

## Statement

You may change a model to get more reward, but it must not move further than a certain distance from what it was. What is the best model within reach? For a question with $K$ possible answers, there is an exact answer. It explains two things: what training with a penalty leads to, and why [DPO](lm-dpo-loss) can read a reward out of a model.

The old model gives the answers the probabilities $\pi_{\text{ref}}$, and their rewards are $r$. Among all models with the same strength of the penalty $\beta > 0$, the best one is the old one, *tilted* towards the reward:

$$\pi_\beta(k) = \frac{1}{Z}\; \pi_{\text{ref}}(k)\; e^{r_k / \beta}$$

$Z$ makes the probabilities add up to 1. A small $\beta$ tilts strongly. The distance is $\text{KL}(\pi \,\|\, \pi_{\text{ref}}) = \sum_k \pi(k) \ln \frac{\pi(k)}{\pi_{\text{ref}}(k)}$.

- `tilt(ref, rewards, beta)` returns $\pi_\beta$, $(K,)$.
- `implied_rewards(policy, ref, beta)` goes the other way. It returns the rewards for which `policy` is the best model, $(K,)$. Rewards are only known up to a constant, so choose it such that their mean under `ref`, $\sum_k \pi_{\text{ref}}(k)\, r_k$, is 0.
- `best_within(ref, rewards, limit)` returns the model with the highest expected reward whose distance is at most `limit`. That is $\pi_\beta$ for the $\beta$ at which the distance is `limit`.

### Example

Three answers. The more the model may move, the more it says what brings the most reward. From the last model, the rewards are read back, moved by a constant.

```python
ref, rewards = np.array([0.6, 0.3, 0.1]), np.array([0.0, 1.0, 2.0])
for limit in (0.01, 0.1, 0.5):
    policy = best_within(ref, rewards, limit)
    print(limit, policy.round(3), f"reward {policy @ rewards:.2f}")
r = implied_rewards(tilt(ref, rewards, 0.5), ref, 0.5)
print(r.round(3), (r - r[0]).round(3))
```

```text output
0.01 [0.537 0.329 0.134] reward 0.60
0.1 [0.406 0.37  0.224] reward 0.82
0.5 [0.198 0.362 0.44 ] reward 1.24
[-0.5  0.5  1.5] [0. 1. 2.]
```

### Rules

- All probabilities are above 0, and not all rewards are equal.
- `rewards / beta` can be in the thousands without an overflow.
- `limit` is above 0, and small enough that a $\beta$ between $10^{-3}$ and $10^{6}$ reaches it. The distance of the result may be off by $10^{-6}$.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: stay with logarithms</summary>

$\ln \pi_\beta = \ln \pi_{\text{ref}} + r / \beta - \ln Z$. That is a softmax of $\ln \pi_{\text{ref}} + r/\beta$.

</details>

<details>
<summary>Hint 2: solve for the reward</summary>

Move everything except $r_k$ to the other side. Which part is the same for all $k$? It can be anything, and you choose it so that the mean is right.

</details>

<details>
<summary>Hint 3: searching β</summary>

The distance only falls when $\beta$ grows. So halve a range. Since it reaches from $10^{-3}$ to $10^6$, halve it on a logarithmic scale.

</details>

## Theory

### Why the tilted model is the best one

Take any model $\pi$ and compute expected reward minus $\beta$ times its distance:

$$\sum_k \pi(k)\, r_k - \beta \sum_k \pi(k) \ln \frac{\pi(k)}{\pi_{\text{ref}}(k)} = \beta \ln Z - \beta\, \text{KL}(\pi \,\|\, \pi_\beta)$$

One gets this by putting $r_k = \beta \ln \frac{\pi_\beta(k)}{\pi_{\text{ref}}(k)} + \beta \ln Z$ into the first sum. A distance is never negative, and it is 0 only for $\pi = \pi_\beta$. So no other model is better.

It is also the best one with *its* distance. If another model had the same distance and more reward, it would win here too, and it cannot.

### The road back

The same equation says that every model can be seen as the best one for some reward: $r_k = \beta \ln \frac{\pi(k)}{\pi_{\text{ref}}(k)}$ plus a constant. An answer that has become more likely than it was must have had a high reward. DPO trains the model by treating this *implied* reward like that of a reward model. The constant $Z$, which nobody can compute for a language model, drops out in every comparison of two answers.

## Explanation

[Best of N](rl-alignment-best-of-n-sampling) comes close to this curve without any training: with its distance of about $\ln N$, it gets nearly the reward of the best possible model.

With `limit`, one controls what matters, how far the model moves. $\beta$ alone says little, because it depends on the scale of the rewards: rewards that are ten times as large with the same $\beta$ tilt ten times as strongly. Some programs for training therefore adapt $\beta$ all the time, so that the distance stays where one wants it.

## Afterwards

<details>
<summary>What does the best model look like if reward counts and distance from the old model costs β?</summary>

The old probabilities times e to the power of reward over β, brought back to a sum of 1.

</details>

<details>
<summary>How can one read a reward out of a trained model?</summary>

As β times the logarithm of how much more likely an answer has become. It is known up to a constant, which drops out when two answers are compared.

</details>
