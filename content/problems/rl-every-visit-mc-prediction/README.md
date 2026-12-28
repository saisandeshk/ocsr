---
name: rl-every-visit-mc-prediction
title: Ten visits in one game are not ten games (every-visit Monte Carlo)
tags: [reinforcement-learning, estimation]
difficulty: Intermediate
---

## Statement

What is a state worth? Watch some games, and take the mean of what was still to come each time that the state was visited. This is the *Monte Carlo* way: no map of the world, no guesses, only results. One question is left open. If a game comes through the same state five times, does it count five times, or once?

- *Every visit* counts each of them.
- *First visit* counts a state once per game: from its first visit on.

Both come to the true value in the end. After a few games they can be far apart, and one of them is wrong in a way that one should know.

An episode is a list of pairs `(state, reward)` in their order: the state, and the reward that came right after it. What was still to come from step $t$ on is the [discounted return](rl-compute-discounted-return)

$$G_t = r_t + \gamma\, r_{t+1} + \gamma^2 r_{t+2} + \dots$$

Write `visit_values(episodes, gamma, every)`. It returns a dict, state to the mean of $G_t$: over all visits in all episodes if `every` is `True`, and over the first visit in each episode if it is `False`.

### Example

A machine earns 1 every day. In the evening it breaks with a probability of 0.1, and that is the end. On average it earns 10. Each log is one machine. First, each log gives an estimate of its own, and the mean of these is taken. Then all logs go into one estimate.

```python
rng = np.random.default_rng(0)
logs = [[("runs", 1.0)] * rng.geometric(0.1) for _ in range(5000)]
for every in (False, True):
    alone = [visit_values([log], 1.0, every)["runs"] for log in logs]
    together = visit_values(logs, 1.0, every)["runs"]
    print(every, round(np.mean(alone), 2), round(together, 2))
```

```text output
False 10.14 10.14
True 5.57 10.27
```

From a single log, *every visit* says 5.57 on average. That is hardly more than half of the truth.

### Rules

- A state that no episode has visited is not in the result. An episode may be empty.
- States can be anything that may be a key of a dict.
- An episode can have 100,000 steps, so going through its rest again for every step is too slow.
- `episodes` is not changed.

### Hints

<details>
<summary>Hint 1: from the end to the beginning</summary>

$G_t$ can be computed from $G_{t+1}$ with one multiplication and one addition. In which direction do you have to go through the episode?

</details>

<details>
<summary>Hint 2: which visit was the first?</summary>

If you go backward, the first visit comes last. Either find out before where each state occurs first, or note $G$ in a dict of this episode, so that an earlier visit writes over a later one.

</details>

## Theory

### Where the 5.5 comes from

A machine that ran $n$ days gives the returns $n, n - 1, \dots, 1$: on its last day, only 1 was still to come. Their mean is $(n + 1)/2$. With 10 days on average, that makes $(10 + 1)/2 = 5.5$. The visits in one game are not independent of each other. They all look at the same end, and the late ones look at it from close by.

The first visit has no such trouble. A game from there on is a fresh game that begins in this state, and its mean is right from the first log on: the estimate is *unbiased*.

### And why it is right in the end

With many logs in one estimate, long games come with many visits, and so with more weight:

$$\frac{\text{sum of all } G}{\text{number of visits}} \to \frac{E[n(n+1)/2]}{E[n]} = 10$$

The mistake shrinks like $1/\text{games}$. Every visit is *biased*, and *consistent*. It has more numbers to average, too, so its results often scatter less. That is why both are used.

## Explanation

One pass backward over the episode gives all returns. For the first visit, the solution notes the place where each state occurs first, and lets only this one count. With `gamma` below 1, nothing changes.

The mistake of the example is common outside of games. Ask the passengers of a bus line how full their bus is, and the full buses answer more often. Take ten pictures of one patient as ten cases, and the interval looks far too narrow. Rows that come from the same source are no independent rows.

What this method cannot do is learn before a game is over. [Learning from the next guess](research-gae-td-residuals) can.

## Afterwards

<details>
<summary>What is the difference between first-visit and every-visit Monte Carlo?</summary>

First visit counts a state once per game, with the return from its first visit on. Every visit counts the return from each visit. Both approach the true value with many games.

</details>

<details>
<summary>Why is every-visit Monte Carlo wrong on average after a single game?</summary>

The visits of one game share the same end. Later visits lie closer to it and have less to come, and they pull the mean down (or up, if what is still to come is a cost).

</details>

<details>
<summary>What do unbiased and consistent mean?</summary>

Unbiased: right on average, also with little data. Consistent: right in the end, with more and more data. Every-visit Monte Carlo is the second without the first.

</details>
