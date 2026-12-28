---
name: rl-alignment-best-of-n-sampling
title: What best of N does to a model
tags: [alignment, sampling, probability]
difficulty: Advanced
---

## Statement

Let a model answer $n$ times and show only the answer with the highest reward. This is *best of N*. It needs no training and is hard to beat. One can also see it as a new model, which gives good answers more often than the old one. How different is this new model, and what does it gain?

For a question with $K$ possible answers, both can be computed exactly, without drawing a single answer.

- `best_of_n(probs, rewards, n)` gets the probabilities of the $K$ answers and their rewards, both $(K,)$. It returns the probability with which each answer is shown, $(K,)$, if $n$ answers are drawn independently. If several of the drawn ones share the highest reward, the one that was drawn first is shown.
- `gain_and_cost(probs, rewards, n)` returns two numbers. The first is the expected reward of the new model minus that of the old one. The second is the distance between the two, the KL divergence of the new model $p'$ from the old one $p$:

$$\sum_{k} p'_k \ln \frac{p'_k}{p_k}$$

### Example

Four answers, and the best one is rare. More attempts bring less and less, and move the model further and further away.

```python
probs, rewards = np.array([0.4, 0.3, 0.2, 0.1]), np.array([0.0, 1.0, 2.0, 3.0])
for n in (2, 4, 16, 64):
    gain, cost = gain_and_cost(probs, rewards, n)
    print(f"{n:2}  {best_of_n(probs, rewards, n).round(3)}  {gain:.2f}  {cost:.2f}")
```

```text output
 2  [0.16 0.33 0.32 0.19]  0.54  0.16
 4  [0.026 0.214 0.416 0.344]  1.08  0.59
16  [0.    0.003 0.182 0.815]  1.81  1.68
64  [0.    0.    0.001 0.999]  2.00  2.29
```

### Rules

- `probs` adds up to 1, and all of its entries are above 0. The answers stand in no particular order.
- Answers may have equal rewards, also exactly equal ones only: compare them with `==` and `<`.
- `n` is at least 1. With `n=1`, the new model is the old one.
- The results are exact up to rounding.
- For large $n$, some entries can become 0. Such an entry adds nothing to the distance.

### Hints

<details>
<summary>Hint 1: the best one is at most r</summary>

It is hard to say directly how likely it is that the best of $n$ answers has the reward $r$. How likely is it that *all* $n$ answers have a reward of at most $r$?

</details>

<details>
<summary>Hint 2: from "at most" to "exactly"</summary>

The best is exactly $r$ if all are at most $r$, but not all are below $r$. Both probabilities are a sum over some answers, to the power of $n$.

</details>

<details>
<summary>Hint 3: equal rewards</summary>

Several answers with the reward $r$ share the probability that the best is $r$. The first one that is drawn is any of them, in proportion to how often it comes up.

</details>

## Theory

### The best of n, exactly

Let $F(r)$ be the probability that one answer has a reward of at most $r$, and $F^-(r)$ that it is below $r$. All $n$ are at most $r$ with $F(r)^n$. So the best has the reward $r$ with

$$F(r)^n - F^-(r)^n$$

For the best answer of all, $F = 1$, and this is $1 - (1 - p)^n$: the probability that it is drawn at least once.

### The price is a logarithm

If all rewards differ and no answer is common, the distance is $\ln n - \frac{n-1}{n}$, whatever the rewards are. For 4 attempts, that is 0.64, for 100 it is 3.6. In the example it stays below, and it cannot go over $\ln \frac{1}{0.1} = 2.3$: the new model can at most always give the best answer, and the old one gives it with a probability of 0.1.

The gain grows slower still. For normally distributed rewards, it is about 1.03 standard deviations for $n = 4$, 1.77 for 16 and 2.5 for 100.

## Explanation

The distance says how much one trusts the reward. A model that was trained with a reward gets a penalty for the [distance](lm-kl-penalized-rewards) from where it began, and best of N has such a limit built in: $\ln n$. That is a reason why it is so hard to beat. For the same distance, trained models rarely gain much more.

It also shows where the danger is. The reward is only a model of what people want. With $n$ in the thousands, the answers that are shown are those where it is most wrong in the good direction. [Over-optimization](rl-alignment-reward-hacking-goodharts-law) is about that.

What best of N costs is time: every answer that is shown has been paid for $n$ times. Training a model to give right away what the best of N would give is called *distillation* of best of N.

## Afterwards

<details>
<summary>How likely is it that n attempts contain an answer that comes up with the probability p?</summary>

$1 - (1 - p)^n$: one minus the probability that it is missing every time.

</details>

<details>
<summary>How far does best of N move a model at most?</summary>

By a KL divergence of about ln n. So ten times the attempts add 2.3, and the gain in reward grows slower still.

</details>
