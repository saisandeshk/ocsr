---
name: rl-bandit-testbed
title: What learning costs (regret)
tags: [bandits, simulation, evaluation]
difficulty: Intermediate
---

## Statement

Before a rule that chooses what to show meets real visitors, it is tried on a simulator whose truth is known. There one can say exactly what the rule loses by not knowing the truth. This loss is called *regret*: in each round, the true rate of the best arm minus the true rate of the arm that was pulled, added up over the rounds,

$$R_T = \sum_{t=1}^{T} (\mu^* - \mu_{a_t})$$

Write `run(policy, rates, rounds, rng)`, which plays one rule on arms with the true click rates `rates`, and returns the regret after each round, shape `(rounds,)`. A `policy` is a function `policy(wins, losses, rng)`. It gets two integer arrays with one number per arm, how often the arm was clicked and how often not, and returns the arm to pull. A pull of arm $i$ is a click with the probability `rates[i]`.

### Example

Two rules on three arms, mean of 100 runs. `greedy` always takes the best mean so far. `thompson` draws a plausible rate for each arm from what was seen, and takes the arm with the largest draw. Both are in the starter.

```python
rates = np.array([0.5, 0.6, 0.8])
for policy in (greedy, thompson):
    runs = [run(policy, rates, 1000, np.random.default_rng(i)) for i in range(100)]
    mean = np.mean(runs, axis=0)
    print(f"{policy.__name__:9}", mean[[9, 99, 499, 999]].round(1))
```

```text output
greedy    [ 1.3  7.  28.8 55.8]
thompson  [ 1.3  6.2 11.2 12.6]
```

The columns stand for the rounds 10, 100, 500 and 1,000. `greedy` goes on losing about 5 clicks in every 100 rounds, forever: in some runs, it settles on the wrong arm. The curve of `thompson` flattens.

### Rules

- Both counts start at 0 for each arm.
- In each round, first the policy chooses, with `rng`. Then the click is drawn, as `rng.random() < rates[arm]`. The same `rng` serves both.
- The regret is computed from `rates`, not from the clicks.
- The policy gets the counts as they are before the round. `rates` is not changed.

### Hints

<details>
<summary>Hint 1: two sides of the table</summary>

The simulator knows the rates. The policy must not see them. What passes from one side to the other in each round?

</details>

<details>
<summary>Hint 2: the loss of a round</summary>

`rates.max() - rates[arm]` has no chance in it. Note it for each round, and add up at the end with `np.cumsum`.

</details>

## Theory

### Why not count the clicks?

Clicks are noisy. With a rate of 0.8, 1,000 pulls of the best arm give 800 clicks, give or take 13. A comparison of two rules by their clicks would need far more runs, and could even say that a rule was better than always playing the best arm. The regret takes the noise out: what is compared is the choices, not the luck.

### Reading the curve

- A straight line that keeps rising: the rule goes on losing. Either it settled on a wrong arm in some runs, or it explores a fixed share of the time.
- A curve that flattens: the rule has found the best arm and checks the others more and more rarely. No rule that works for all rates can do better than a loss that grows like $\ln T$.

### Thompson sampling in three lines

After $w$ clicks and $l$ misses, and with every rate equally plausible at the start, the plausible rates of an arm follow the distribution $\text{Beta}(1 + w, 1 + l)$. Drawing one rate per arm and taking the largest pulls each arm as often as it is probable that it is the best one. An arm that is hardly known has a wide distribution, so it gets its turn now and then.

## Explanation

The solution has the same three steps in each round: choose, draw, count. Everything else is bookkeeping.

A single run says little. In one run, `greedy` can be perfect, in the next it is stuck from round 20 on. So one always averages over many runs, with a seed for each, and shows the spread as well.

If the policy and the clicks shared a seed but had two generators, both would draw the same numbers. The choice and the click would then depend on each other, and the result would be wrong without any error message. One generator for both, as here, avoids that. So do two with different seeds.

## Afterwards

<details>
<summary>What is the regret of a rule that chooses?</summary>

The sum over all rounds of the best arm's true rate minus the true rate of the arm that was pulled. It measures the choices, without the luck of the clicks.

</details>

<details>
<summary>A regret curve rises in a straight line for 10,000 rounds. What does the rule do wrong?</summary>

It never stops losing: in some runs, it is stuck on a wrong arm, or it explores a fixed share of its rounds. A good rule's curve flattens.

</details>
