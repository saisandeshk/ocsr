---
name: rl-double-q-learning
title: The largest guess is too large (double Q-learning)
tags: [reinforcement-learning, estimation, statistics]
difficulty: Intermediate
---

## Statement

Ten slot machines stand in a hall. Each one loses 0.10 per game on average, with wins and losses around 1. A visitor tries each a few times. One of them has paid well so far, by luck, and the visitor thinks: this one is worth it. [Q-learning](rl-alignment-tabular-q-learning) thinks so too. Its $\max_b Q(t, b)$ picks the largest of ten uncertain numbers, and the largest is mostly one with good luck in it.

The way out needs two tables that have seen *different* games. One says which action is the best. The other one says what it is worth. It has no reason to have had luck with the same one. This is *double Q-learning*.

- `update(chooser, judge, s, a, r, t, done, lr, gamma)` changes `chooser`, $(S, A)$, in place after one step, and leaves `judge` alone. With $C$ for the first and $J$ for the second:

$$b^* = \arg\max_b C(t, b) \qquad\qquad C(s, a) \leftarrow C(s, a) + \eta\, \Big(r + \gamma\, J(t, b^*) - C(s, a)\Big)$$

- `double_q(play, start, S, A, games, lr, gamma, eps, rng)` keeps two tables of zeros, `one` and `two`. In each step, it chooses with `choose(one + two, s, eps, rng)` and plays with `play(s, a, rng)`, which returns `(t, r, done)`. Then it tosses a coin: if `rng.random() < 0.5`, `one` learns and `two` judges, otherwise the other way around. Return `(one + two) / 2`.

### Example

At the door, action 0 goes home and pays nothing. All others lead into the hall. Going home is right. How many of 200 players go in when their games are over, and what do they think is waiting for them?

```python
rngs = [np.random.default_rng(i) for i in range(200)]
for games in (100, 300, 1000):
    line = f"{games:4} games:"
    for learner in (q_learning, double_q):
        tables = [learner(hall, 0, 2, 10, games, 0.1, 1.0, 0.1, r) for r in rngs]
        inside = np.mean([Q[0].argmax() > 0 for Q in tables])
        hope = np.mean([Q[0, 1:].max() for Q in tables])
        line += f"  {learner.__name__}: {inside:3.0%} go in, hope {hope:+.3f}"
    print(line)
```

```text output
 100 games:  q_learning: 83% go in, hope +0.088  double_q: 13% go in, hope +0.007
 300 games:  q_learning: 21% go in, hope +0.017  double_q:  2% go in, hope -0.000
1000 games:  q_learning:  4% go in, hope -0.015  double_q:  1% go in, hope -0.026
```

After 100 games, most players with Q-learning walk into a hall that takes their money.

### Rules

- If the step ended the game, the target is $r$ alone.
- If several actions are equally good for the chooser, the first one counts.
- The order in each step: `choose`, `play`, then the coin.

### Hints

<details>
<summary>Hint 1: two names for two tables</summary>

`update` does not have to know which table is which. Call it with the two in one order or in the other.

</details>

<details>
<summary>Hint 2: what comes from where</summary>

The place of the best action comes from one table, the number at this place from the other. In NumPy, that is an `argmax` of one row as the index into a row of the other.

</details>

## Theory

### How much is too much?

Take ten machines that are all worth 0, and estimate each with an error of size $\sigma$. The largest of the ten estimates is $1.54\,\sigma$ on average, not 0. No single estimate leans to one side. Taking the largest makes the mistake. With 100 machines it is $2.51\,\sigma$: more actions, more mistakes.

And it spreads. The value that is too large becomes the target for the state before, where the maximum is taken again.

### Why the second table helps

Let the first table pick machine 7. It did so because of its own luck with it. The second table's error for machine 7 has nothing to do with that, and is 0 on average. So its number is an honest one for a machine that was picked by somebody else.

It can be too *low* for the best action. If the first table picks a machine that is not the best, the second one gives the true value of a worse machine. That mistake is mostly the smaller one, and it makes nobody run into a hall.

It is the same as with test sets. Whoever picks the best of 50 models by their score on a test set must not report that score. [It takes new rows](evaluation-nested-cross-validation) for an honest number.

## Explanation

Each table learns from about half of the steps, so both learn more slowly. For choosing, the sum of the two is used. It knows what both know.

After 1,000 games, Q-learning has understood it as well, since it has been in the hall often enough. The mistake goes away with experience. But until then it has cost real money, and in a large world most places are visited only a few times.

For networks, one does not train two. There is a second one already, [the old copy that gives the targets](rl-target-networks). [Double DQN](research-double-dqn-target) lets it judge.

## Afterwards

<details>
<summary>Why does Q-learning think too well of its actions?</summary>

It takes the largest of several uncertain values. The largest is mostly one with a lucky error, so it is too large on average, even if no single value leans to one side.

</details>

<details>
<summary>How does double Q-learning avoid that?</summary>

One table picks the best action, and another one, from other steps, says what it is worth. The second one's errors have nothing to do with the choice.

</details>

<details>
<summary>Where outside of reinforcement learning does the same mistake appear?</summary>

Wherever one picks the best by a noisy number and then reports the same number: the best of many models on one test set, the best fund of last year.

</details>
