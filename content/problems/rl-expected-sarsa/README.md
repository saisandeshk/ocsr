---
name: rl-expected-sarsa
title: Do not toss a coin that you can compute (expected SARSA)
tags: [reinforcement-learning, estimation]
difficulty: Intermediate
---

## Statement

[SARSA](rl-sarsa-control) learns from the action that it takes next. Mostly this is the best one, but in one of ten cases a random one, and then a good step looks terrible: it led to a place where chance then jumped off the cliff. The player blames the step for its own dice.

But it knows its dice. In the next state $t$, it takes a random action with the probability $\varepsilon$, all of them equally likely, and otherwise the best one. So it can compute what comes on average, and need not wait for what chance picks:

$$V(t) = (1 - \varepsilon) \max_b Q(t, b) + \varepsilon\, \frac{1}{A} \sum_b Q(t, b)$$

This is *expected SARSA*. The rest stays the same: $Q(s, a) \leftarrow Q(s, a) + \eta\,\big(r + \gamma V(t) - Q(s, a)\big)$.

- `worth(row, eps)` returns $V$ for one state as a `float`. `row` holds its $A$ action values.
- `expected_sarsa(play, start, S, A, games, lr, gamma, eps, rng)` begins with a table of zeros, plays so many games and returns the table, $(S, A)$. `play(s, a, rng)` makes a step and returns `(t, r, done)`. `choose(Q, s, eps, rng)` picks an action.

### Example

The [cliff](rl-sarsa-control) again, with 500 games to learn. Then 1,000 games with the finished table show what it is worth. The only thing that changes is how far each step moves the table.

```python
def one(learner, lr, seed):
    rng = np.random.default_rng(seed)
    Q = learner(cliff, 24, 32, 4, 500, lr, 1.0, 0.1, rng)
    return earn(Q, 0.1, np.random.default_rng(9))

for lr in (0.1, 0.5, 1.0):
    line = f"lr {lr}:"
    for learner in (sarsa, expected_sarsa):
        won = np.mean([one(learner, lr, seed) for seed in range(5)])
        line += f"  {learner.__name__} {won:.1f}"
    print(line)
```

```text output
lr 0.1:  sarsa -18.3  expected_sarsa -18.0
lr 0.5:  sarsa -18.0  expected_sarsa -17.3
lr 1.0:  sarsa -48.4  expected_sarsa -16.8
```

With `lr` 1, every step overwrites what the table knew. SARSA forgets everything at the first bad luck, and what it earns depends on when that was: over 20 seeds, between -17 and -149. In a world without chance, expected SARSA has nothing to forget, and earns -16.8 with every one of them.

### Rules

- If the step ended the game, nothing comes after it, and the target is $r$ alone.
- In each step, choose first, then play, then change the table, and go on. `choose` is called once per step.
- `worth` does not change the row.

### Hints

<details>
<summary>Hint 1: where the loop begins</summary>

SARSA had to know the next action before it could learn. Is that still so? Compare with the loop of [Q-learning](rl-alignment-tabular-q-learning).

</details>

<details>
<summary>Hint 2: the best one is drawn twice</summary>

A random pick can hit the best action too. In the formula, it stands in both terms.

</details>

## Theory

### The same mean, less noise

SARSA's target $r + \gamma\, Q(t, b)$ changes with $b$. Its mean over the player's choices of $b$ is exactly the target of expected SARSA. So both go to the same table. What SARSA has in addition is the scatter of its own dice, and it takes many small steps to average that out.

A small `lr` averages over many steps and learns slowly. A large one learns fast and keeps the noise. If there is less noise, one may take larger steps. Here the cliff itself has no chance in it, so without the dice nothing is left that has to be averaged, and even `lr` 1 works.

### Q-learning is a special case

Nothing forces the average to be the one of the player itself. Take the average over how *another* player would act, and the table learns that one's worth. For a player who never errs, $\varepsilon = 0$, the formula becomes $\max_b Q(t, b)$, and this is Q-learning.

## Explanation

The loop is that of Q-learning, with `worth` in the place of the maximum. The price is a sum over all actions for each step. With 4 actions it costs nothing. With a million of them, or with a steering wheel that can stand at any angle, one goes back to drawing.

The idea is worth more than the method: whatever you can compute in an estimate, do not leave to chance. In statistics, this is the Rao-Blackwell idea. It is also why one counts [half a win for a tie](research-summarize-win-rate) and does not toss a coin for it.

## Afterwards

<details>
<summary>What does expected SARSA do differently from SARSA?</summary>

It learns from the average over all actions that the player might take next, weighted with their probabilities, and not from the one that chance picks.

</details>

<details>
<summary>Why can expected SARSA take larger steps?</summary>

Its target has less noise, since the player's own dice are averaged out. In a world without chance none is left, and it may even overwrite the old value completely.

</details>

<details>
<summary>How are Q-learning and expected SARSA related?</summary>

Q-learning is expected SARSA for a player who always takes the best action.

</details>
