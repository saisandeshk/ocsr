---
name: lm-kl-penalized-rewards
title: "A leash for every word"
tags: [rlhf, preferences, llm, masking]
difficulty: Intermediate
---

## Statement

A model that is trained only for the points of a reward model finds its holes. It learns to flatter, or it repeats a phrase that scores well, and its language falls apart. So it is held on a leash: for each word, it pays for being further away from the model it was at the start, the reference. The points for the answer come only once, at its last word.

For an answer with the words $0$ to $\ell - 1$:

$$r_t = -\beta \left(\log \pi(y_t) - \log \pi_{\text{ref}}(y_t)\right) \;+\; \begin{cases} R & t = \ell - 1 \\ 0 & \text{otherwise} \end{cases}$$

- `kl_penalized_rewards(logp_policy, logp_ref, final_reward, lengths, beta)` returns the rewards for all words, `(B, T)`.
- `mean_kl(logp_policy, logp_ref, lengths)` returns how far the policy has gone, a `float`: the mean of $\log \pi - \log \pi_{\text{ref}}$ over all real words of the batch.

| array | shape | |
|---|---|---|
| `logp_policy`, `logp_ref` | `(B, T)` | log-probability of each written word, from both models |
| `final_reward` | `(B,)` | the points $R$ for each answer |
| `lengths` | `(B,)` | real words of each answer, at least 1. Behind them comes filler |

### Example

Two answers, 3 words and 1 word long. At the second word of the first one, the policy is more certain than the reference by 2, and with $\beta = 0.5$ it pays 1 for that.

```python
policy = np.array([[-1.0, -1.0, -3.0], [-2.0, -9.0, -9.0]])
ref = np.array([[-1.0, -3.0, -3.0], [-2.0, -1.0, -1.0]])
points, lengths = np.array([10.0, 7.0]), np.array([3, 1])
print(kl_penalized_rewards(policy, ref, points, lengths, beta=0.5))
print(mean_kl(policy, ref, lengths))
```

```text output
[[-0. -1. 10.]
 [ 7.  0.  0.]]
0.5
```

### Rules

- Filler words get exactly 0, whatever stands in the arrays there.
- The points are added at the last real word, on top of its penalty.
- `mean_kl` divides by the number of real words, and it may come out negative.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a mask from lengths</summary>

Position `t` is a real word if it is smaller than the length of its row. Which shape do the lengths need to be compared with all positions?

</details>

<details>
<summary>Hint 2: another column in each row</summary>

The last word is somewhere else in each row. If you index an array with two lists, one for the rows and one for the columns, what do you get?

</details>

<details>
<summary>Hint 3: two things at one place</summary>

The last word has a penalty already. Which operator keeps it when the points come?

</details>

## Theory

### Why the difference of two logarithms is the distance

The [KL divergence](rl-alignment-kl-divergence-distillation-rlhf-penalty) from the policy to the reference is

$$\text{KL}(\pi \,\|\, \pi_{\text{ref}}) = \sum_y \pi(y) \log\frac{\pi(y)}{\pi_{\text{ref}}(y)}$$

That is the mean of $\log\pi(y) - \log\pi_{\text{ref}}(y)$ over words that are drawn from $\pi$. And that is what the words of an answer are: the policy has written them. So one does not have to sum over the whole vocabulary. Each written word gives one sample of the distance, which may be negative, and on average they are right.

## Explanation

With `lengths - 1` as the column and the row numbers beside it, one line reaches the last word of every answer. `rewards[:, lengths - 1]` would be something else: these columns in **all** rows.

The points come at the end since the reward model reads the finished answer. The leash pulls at every word, and this helps: the model learns at which words it has gone away, and not only that it has done so somewhere.

$\beta$ is the length of the leash. If it is 0, the model finds the holes of the reward model. If it is large, nothing is learned. Many programs change it while training, so that `mean_kl` stays near a value that was chosen in advance. If `mean_kl` keeps growing while the points go up, the model is probably cheating.

## Afterwards

<details>
<summary>Why does a model in RLHF pay for the distance to its reference?</summary>

The reward model is only an approximation. Without a penalty, the policy finds answers that score well and are bad.

</details>

<details>
<summary>How do you estimate the KL divergence from written words, without the whole vocabulary?</summary>

Take the mean of $\log\pi - \log\pi_{\text{ref}}$ over the words that the policy has written. They are samples from the policy.

</details>

<details>
<summary>At which word does the reward of the reward model arrive, and at which the penalty?</summary>

The reward at the last real word, the penalty at each word.

</details>
