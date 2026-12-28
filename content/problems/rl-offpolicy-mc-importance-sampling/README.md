---
name: rl-offpolicy-mc-importance-sampling
title: What would another player have won? (importance sampling)
tags: [reinforcement-learning, evaluation, sampling]
difficulty: Advanced
---

## Statement

There are logs of a player who tossed a coin at every step. What would a better player have won? It has never played, and may not be allowed to before one knows. The logs contain the answer, in part: now and then, the coin did by chance what the better player would have done. *Importance sampling* gives such games more weight, and others less.

Let $b$ be the player who made the logs (the *behavior*), and $\pi$ the one in question (the *target*). A game counts as much as it is more probable under $\pi$ than under $b$:

$$w = \prod_t \frac{\pi(a_t \mid s_t)}{b(a_t \mid s_t)}$$

A game is a list of `(state, action, reward)`. `target` and `behavior` are arrays $(S, A)$ with the probability of each action in each state.

- `weights(games, target, behavior)` returns the weight of each game, an array $(N,)$.
- `off_policy(games, target, behavior, gamma)` returns three floats. With $G$ as the [discounted return](rl-compute-discounted-return) of a game from its first step on:

$$\text{ordinary} = \frac{1}{N} \sum_i w_i\, G_i \qquad \text{weighted} = \frac{\sum_i w_i\, G_i}{\sum_i w_i} \qquad \text{effective} = \frac{\left(\sum_i w_i\right)^2}{\sum_i w_i^2}$$

The last one says how many games of the target player the logs are worth: it is $N$ if all weights are equal, and 1 if one game outweighs all others.

### Example

A corridor of five squares. Each step that ends in the last one pays 1. The coin goes left or right, the target goes right with a probability of 0.9. `truth` is what the target really wins, computed from the map. One estimate takes 1,000 games. Ten of them show how far they lie apart.

```python
fair, bold = np.full((5, 2), 0.5), np.tile([0.1, 0.9], (5, 1))
for steps, truth in ((5, 1.31), (10, 5.62), (20, 14.50)):
    runs = []
    for seed in range(10):
        rng = np.random.default_rng(seed)
        games = [walk(steps, fair, rng) for _ in range(1000)]
        runs.append(off_policy(games, bold, fair, 1.0))
    low, high = np.min(runs, axis=0), np.max(runs, axis=0)
    print(f"{steps:2} steps, truth {truth:5.2f}: ", end="")
    print(f"ordinary {low[0]:5.2f} to {high[0]:5.2f}", end="  ")
    print(f"weighted {low[1]:5.2f} to {high[1]:5.2f}", end="  ")
    print(f"worth {np.median(runs, axis=0)[2]:2.0f}")
```

```text output
 5 steps, truth  1.31: ordinary  1.05 to  1.77  weighted  1.18 to  1.44  worth 85
10 steps, truth  5.62: ordinary  3.04 to 12.91  weighted  4.81 to  6.34  worth 10
20 steps, truth 14.50: ordinary  1.35 to 31.87  weighted 11.00 to 14.58  worth  4
```

For 20 steps, the ordinary estimate can be anything, and the weighted one is mostly too low. The last column is the median of `effective`: 1,000 long games are worth about four.

### Rules

- The behavior had a probability above 0 for every action in the logs. The target may have 0.
- There is at least one game, and each has at least one step.
- If all weights are 0, `weighted` is `nan` and `effective` is 0, without a warning.
- `walk` is in the starter for the example. The arrays and the games are not changed.

### Hints

<details>
<summary>Hint 1: one factor for each step</summary>

For the step `(s, a, r)`, the factor is `target[s, a] / behavior[s, a]`. The reward does not matter for it.

</details>

<details>
<summary>Hint 2: when nothing fits</summary>

If the target never does what is in the logs, both sums are 0. Look at this case before you divide.

</details>

## Theory

### Why the weights are right

A game has the probability $P_b$ under the behavior and $P_\pi$ under the target. The world answers both players in the same way, so its probabilities cancel in the ratio, and only those of the actions are left. That is $w$. One needs no map of the world for it. Then

$$E_b[w\, G] = \sum_{\text{games}} P_b \cdot \frac{P_\pi}{P_b} \cdot G = \sum_{\text{games}} P_\pi\, G = E_\pi[G]$$

So the ordinary estimate is right on average, for any number of games.

### Two ways to be wrong

The ordinary one is right *on average*, and any single result can be far off, even above the largest sum that the game can pay. The weighted one is a mean of real results, so it never leaves their range. With one game it says what this game paid, which is what the behavior won, not the target. This mistake shrinks as the games grow in number. In practice, the weighted one is almost always closer.

### The curse of long games

Each step multiplies the spread of the weights. Here, the mean of $w^2$ grows by the factor $0.5 \cdot (1.8^2 + 0.2^2) = 1.64$ with each step. After 20 steps, that is 20,000. So one needs about 20,000 games of the coin for each game of the target player. No formula helps against it. Only logs of a player who resembles the target do.

## Explanation

Report `effective` next to every estimate of this kind. If it is 5, the estimate is a guess, however many games there were. And even that is too hopeful for long games. It knows only the weights that came up. The heaviest games are so rare under the coin that they are usually missing from the logs, and then nothing in the logs says so.

For long games, one uses more structure. A reward after three steps only depends on the first three actions, so it needs only their factors. That is *per-decision* importance sampling. Others cut off large weights, and accept that the result leans a little.

The same ratio stands in the middle of [PPO](rl-alignment-ppo-clipped-surrogate-objective): it learns from games of the player that it was some steps ago, and clips the ratio so that no single action takes over.

## Afterwards

<details>
<summary>How can one judge a player from the games of another one?</summary>

Give each game the weight with which it is more probable under the new player: the product, over all steps, of the new player's probability for the action by the old one's.

</details>

<details>
<summary>What is the difference between ordinary and weighted importance sampling?</summary>

Ordinary divides by the number of games. It is right on average, and scatters a lot. Weighted divides by the sum of the weights. It leans at first, stays within the range of what was seen, and is mostly closer.

</details>

<details>
<summary>Why does it fail for long games?</summary>

The weight is a product with one factor for each step. After many steps, one game has a huge weight and all others almost none, so the logs are worth a handful of games.

</details>
