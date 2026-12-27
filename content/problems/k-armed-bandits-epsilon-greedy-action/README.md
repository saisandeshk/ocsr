---
name: k-armed-bandits-epsilon-greedy-action
title: Mostly the best, sometimes any, with the probability on record
tags: [bandits, exploration]
difficulty: Beginner
---

## Statement

Ten movies compete for one slot on the home page. Always showing the one with the best click rate so far has a flaw: a good movie that was unlucky in its first five showings is never seen again. *ε-greedy* keeps the door open. With the probability $\varepsilon$ it shows any movie at random, and otherwise the one that looks best.

Whoever wants to judge another rule later from the log of this one needs to know how probable each choice was. So the choice is made in two steps, and the probability is written down. Write

- `epsilon_greedy_probabilities(q_values, epsilon)`: the probability of each of the $K$ arms, shape $(K,)$. `q_values` holds the mean reward of each arm so far, shape $(K,)$. If several arms are best, they share the greedy part equally.
- `epsilon_greedy_action(q_values, epsilon, rng)`: the pair `(arm, probability)`. The arm is an `int` drawn with those probabilities, and the probability is the one of the drawn arm, as a `float`.

### Example

With $\varepsilon = 0.2$ and four arms, each one gets $0.05$ for being any, and the best one $0.8$ on top.

```python
one_best = np.array([0.1, 0.7, 0.3, 0.2])
two_best = np.array([0.7, 0.1, 0.7, 0.2])
print(epsilon_greedy_probabilities(one_best, 0.2))
print(epsilon_greedy_probabilities(two_best, 0.2))
print(epsilon_greedy_action(one_best, 0.0, np.random.default_rng(0)))
```

```text output
[0.05 0.85 0.05 0.05]
[0.45 0.05 0.45 0.05]
(1, 1.0)
```

### Rules

- Exploring may also hit the best arm: with the probability $\varepsilon$, *all* arms are equally likely.
- Arms are tied if their values are exactly equal.
- All randomness comes from `rng`, a `np.random.Generator`. `q_values` is not changed.

### Hints

<details>
<summary>Hint 1: two rules, added up</summary>

The probability of an arm is that of "explored, and it was this one" plus that of "did not explore, and this one is the best". The first part is the same for all arms.

</details>

<details>
<summary>Hint 2: who shares the rest?</summary>

`q_values == q_values.max()` marks the best arms. How many are there?

</details>

<details>
<summary>Hint 3: drawing with given probabilities</summary>

`rng.choice` can take the probabilities as `p`.

</details>

## Theory

### Why a log needs probabilities

Suppose the log says that movie 3 had 4 clicks in 10 showings, and movie 1 had 300 in 900. What would "always show movie 3" have earned? The log can answer if each choice had a known probability above 0: a reward that was seen with the probability $p$ stands for $1/p$ rewards. The mean of

$$\frac{\text{reward}}{p} \quad \text{over the rounds in which the arm was 3, and 0 over the others}$$

is right on average. A rule without chance, such as "always the best", gives every other arm the probability 0. From such a log, nobody can learn what the others would have earned.

### What exploring costs

ε-greedy never stops. After a million rounds, it still gives $\varepsilon$ of them to any arm, bad ones too. The loss grows by the same amount in every round. Rules that explore where they are unsure do better: see [the upper bound](rl-ucb-action-selection).

## Explanation

The usual code draws one random number and then either `rng.integers(K)` or `argmax`. It makes the same choices as often, but the probability of what was chosen is not at hand, and `argmax` gives all ties to the first arm. At the beginning, when all means are 0, that is arm 0 every time.

The sum of all probabilities is $K \cdot \varepsilon/K + (1 - \varepsilon) = 1$, however many arms share the best place.

A frequent mistake is to write $1 - \varepsilon$ into the log for the best arm. It is chosen by the exploring part too, so the right number is $1 - \varepsilon + \varepsilon/K$.

## Afterwards

<details>
<summary>With what probability does ε-greedy choose the single best of K arms?</summary>

$1 - \varepsilon + \varepsilon / K$. The exploring part can hit it as well.

</details>

<details>
<summary>Why should a system that chooses what to show write down the probability of its choice?</summary>

Because only then can another rule be judged from the log: each reward is weighed by one over the probability with which it was seen. Arms with the probability 0 stay unknown.

</details>
