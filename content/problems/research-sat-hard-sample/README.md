---
name: research-sat-hard-sample
title: Look at one place only, and learn from it (hard attention)
tags: [attention, vision, policy-gradient]
difficulty: Advanced
---

## Statement

[Soft attention](research-bahdanau-context-vector) looks at all places of a picture at once, a little here, a lot there. An eye does not do this. It jumps to *one* place and sees nothing of the others. *Hard attention* does the same: the weights $\alpha$ are probabilities, and one place is drawn. Of a million places, only the chosen one has to be looked at closely.

The trouble comes with learning. If place 2 was drawn, and the word that came out was good, what does this say about place 3, at which nobody looked? There is no gradient through a throw of dice. But there is a way to estimate one.

The places have scores $s$, $(L,)$, and $\alpha$ is their softmax. Looking at place $i$ brings the reward $r_i$, for example how likely the right word is then. What we want to increase is the mean reward $\sum_i \alpha_i r_i$.

- `draw_places(scores, n, rng)` draws `n` places by their probabilities and returns their numbers, $(n,)$. Use `rng.choice(L, size=n, p=...)`, once.
- `exact_gradient(scores, rewards)` returns the gradient of the mean reward with respect to the scores, $(L,)$, for the case that all rewards are known. `rewards` is $(L,)$.
- `hard_gradient(scores, places, rewards, baseline=0.0)` estimates the same from the places that were looked at. `places` is $(n,)$, and `rewards` is $(n,)$ too: what each look has brought. It returns the mean over all looks:

$$\frac1n \sum_{m=1}^{n} (r_m - b)\, \big( \text{onehot}(i_m) - \alpha \big)$$

Here $i_m$ is the place of look $m$, and $b$ the `baseline`, a number that does not depend on the place.

### Example

Four places. The estimate gets close to the exact gradient, without ever seeing all rewards at once. How much one single look is off depends on the baseline.

```python
scores, r = np.array([0.5, 0.0, -0.5, 0.2]), np.array([10.0, 11.0, 9.0, 12.0])
print("exact      ", exact_gradient(scores, r).round(2))
places = draw_places(scores, 20_000, np.random.default_rng(0))
for b in (0.0, r[places].mean()):
    print(f"b = {b:4.1f}   ", hard_gradient(scores, places, r[places], b).round(2))
    looks = [hard_gradient(scores, one, r[one], b) for one in places[:2000, None]]
    print("   one look is off by", np.sqrt(np.var(looks, axis=0).sum()).round(1))
```

```text output
exact       [-0.23  0.08 -0.22  0.37]
b =  0.0    [-0.31  0.12 -0.2   0.39]
   one look is off by 9.1
b = 10.6    [-0.23  0.08 -0.23  0.37]
   one look is off by 0.8
```

### Rules

- Scores may be large. The softmax does not overflow.
- `hard_gradient` has no loop over the looks. There is at least one.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the exact one</summary>

The slope of a softmax: if $s_j$ grows, $\alpha_j$ gains and all others lose, $\partial \alpha_i / \partial s_j = \alpha_i\, ([i = j] - \alpha_j)$. Multiply by $r_i$ and add up. What is left has a mean reward in it.

</details>

<details>
<summary>Hint 2: many rows with a single 1</summary>

The term with $\text{onehot}(i_m)$ adds $r_m - b$ at the place $i_m$. For all looks, that is a sum per place: `np.bincount` with weights, or `np.add.at`.

</details>

## Theory

### A gradient without a way through the dice

The mean reward is $J = \sum_i \alpha_i r_i$, and

$$\frac{\partial J}{\partial s} = \sum_i r_i \frac{\partial \alpha_i}{\partial s} = \sum_i \alpha_i \cdot r_i \frac{\partial \ln \alpha_i}{\partial s}$$

since $\partial \alpha = \alpha\, \partial \ln \alpha$. The right side is again a mean over places with the probabilities $\alpha_i$. A mean can be estimated by drawing. For the softmax, $\partial \ln \alpha_i / \partial s = \text{onehot}(i) - \alpha$. This is the formula from above, known as REINFORCE.

In words: raise the score of the place you have looked at, the more so the better it was.

### What the baseline is for

With rewards between 9 and 12, *every* look seems good, and every place that was drawn gets raised. Only over many looks does it turn out that some are raised less than others. This is why a single look is off by 9.

Subtract the mean reward, and a look below the average lowers its place. The mean of the estimate does not change, because $\sum_i \alpha_i\, (\text{onehot}(i) - \alpha) = 0$, whatever $b$ is multiplied with it. The error of a single look falls to a twelfth.

## Explanation

The estimate needs only the rewards of the places that were looked at. The exact gradient needs all, and that is soft attention's price: it computes every place.

In the paper on captions, a model with hard attention and one with soft attention came out about equally good, and a moving average of the rewards served as the baseline. Soft attention has won since, because it trains with ordinary gradients. The formula has become more important than ever all the same. A language model that is trained with rewards draws words where this one draws places, and [a baseline](rl-alignment-policy-gradient-loss) is subtracted there too.

There are other ways out. One draws hard and lets the gradient through as if nothing had happened, or replaces the draw by a soft one that gets harder and harder.

## Afterwards

<details>
<summary>What is the difference between soft and hard attention?</summary>

Soft attention takes the weighted mean of all places. Hard attention draws one place with the weights as probabilities and looks at nothing else.

</details>

<details>
<summary>How can one learn if the choice was made by a draw?</summary>

Raise the logarithm of the probability of what was drawn, in proportion to the reward. On average, this is the gradient of the mean reward.

</details>

<details>
<summary>Why does one subtract a baseline from the reward, and why is that allowed?</summary>

The estimate becomes much less noisy, because only better than usual counts as good. Its mean does not change, since the gradients of the log-probabilities have the mean 0.

</details>
