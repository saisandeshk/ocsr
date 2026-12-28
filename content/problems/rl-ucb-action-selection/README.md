---
name: rl-ucb-action-selection
title: Try what you know little about (UCB1)
tags: [bandits, exploration]
difficulty: Intermediate
---

## Statement

Arm A was pulled 500 times and pays 0.60 on average. Arm B was pulled 4 times and pays 0.55. Which one next? A's number is nearly certain. B's may well be 0.8 in truth. *UCB1* gives each arm the benefit of the doubt: it adds to the mean how much more the arm could plausibly be worth, and pulls the arm with the largest sum,

$$\text{index}_i = \bar\mu_i + \sqrt{\frac{2 \ln t}{n_i}}$$

where $\bar\mu_i$ is the mean reward of arm $i$ so far, $n_i$ how often it was pulled, and $t$ how many pulls there were in total.

Write `ucb1(pull, arms, rounds)`, the whole loop. `pull(arm)` pulls the arm with this number and returns its reward. First pull each of the `arms` arms once, in the order 0, 1, 2, …; after that, always the arm with the largest index. Return the list of the arms that were pulled, `rounds` numbers.

### Example

Three arms that always pay the same: 0.2, 0.5 and 0.9. After 1,000 rounds, the best one was pulled by far the most, but none was forgotten.

```python
pays = [0.2, 0.5, 0.9]
pulled = ucb1(lambda arm: pays[arm], arms=3, rounds=1000)
print(pulled[:12])
print([pulled.count(arm) for arm in range(3)])
```

```text output
[0, 1, 2, 2, 1, 2, 0, 2, 1, 2, 2, 2]
[21, 51, 928]
```

### Rules

- `pull` is called exactly `rounds` times, once per round.
- Of several arms with the same index, the one with the lowest number is pulled.
- `rounds` may be smaller than `arms`. Then the first `rounds` arms are pulled once each.
- $\ln$ is the natural logarithm, and $t$ does not count the pull that is being chosen.

### Hints

<details>
<summary>Hint 1: what do you have to remember?</summary>

Two numbers for each arm: how often it was pulled, and the sum (or the mean) of what it paid. A list of all rewards is not needed.

</details>

<details>
<summary>Hint 2: why each arm once at first?</summary>

Look at the formula with $n_i = 0$. The first round of pulls makes sure that this never happens.

</details>

<details>
<summary>Hint 3: the largest, and the first of them</summary>

`max(range(arms), key=index)` returns the first of several largest ones.

</details>

## Theory

### Where the bonus comes from

For rewards between 0 and 1, Hoeffding's inequality says how far a mean of $n$ rewards may lie below the truth:

$$P(\bar\mu + u \le \mu) \le e^{-2 n u^2}$$

Ask that this probability is at most $t^{-4}$, and solve for $u$: from $2 n u^2 = 4 \ln t$ follows $u = \sqrt{2 \ln t / n}$. So the index is a bound that the true mean almost never exceeds, and it becomes stricter as the rounds go on.

### Why the bad arms fade out

A bad arm is pulled only while its bonus is larger than its distance $\Delta$ to the best one. The bonus falls to $\Delta$ after $n = 2 \ln t / \Delta^2$ pulls, so a bad arm is pulled at most about that often. In the example, this is 28 for arm 0 with $\Delta = 0.7$, which got 21, and 86 for arm 1 with $\Delta = 0.4$, which got 51. The number grows only like $\ln t$. And the closer an arm is to the best, the longer it takes to tell the two apart. ε-greedy pulls its bad arms a fixed share of the time, forever.

## Explanation

The solution keeps `counts` and `totals`. The index of an arm changes even when it is not pulled, since $t$ grows. So all of them are computed anew in each round.

UCB1 involves no chance: the same history leads to the same choice. That is good for tests, and useless as a log for judging other rules, because every choice had the probability 1. Where a log has to serve later comparisons, one takes [ε-greedy](k-armed-bandits-epsilon-greedy-action) or Thompson sampling.

The bonus is meant for rewards between 0 and 1. For rewards in euros or seconds, scale them first. Otherwise the bonus is either drowned or drowns everything.

## Afterwards

<details>
<summary>What does UCB1 add to the mean of an arm, and when is it large?</summary>

A bonus of $\sqrt{2 \ln t / n}$: how far the true mean could plausibly lie above the measured one. It is large for arms that were pulled rarely, and shrinks with every pull.

</details>

<details>
<summary>How often does UCB1 pull a bad arm in t rounds, compared to ε-greedy?</summary>

About $\ln t$ times, and more if the arm is close to the best one. ε-greedy pulls it a fixed share of all rounds.

</details>
