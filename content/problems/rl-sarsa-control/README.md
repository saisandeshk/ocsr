---
name: rl-sarsa-control
title: The safe way and the short way (SARSA)
tags: [reinforcement-learning, exploration]
difficulty: Intermediate
---

## Statement

Along the edge of a cliff runs the shortest way from S to G. One wrong step, and you fall. [Q-learning](rl-alignment-tabular-q-learning) finds this way and walks it, and since it still tries something random now and then, it falls again and again. It has learned what the way is worth for somebody who never stumbles.

*SARSA* learns what a way is worth for the one who walks it, stumbles included. The difference is one word. Q-learning asks for the *best* action in the next state, SARSA for the one that is *really taken* there. For a step from $s$ to $t$ with the reward $r$, and the action $b$ that comes next:

$$Q(s, a) \leftarrow Q(s, a) + \eta\, \Big(r + \gamma\, Q(t, b) - Q(s, a)\Big)$$

The name lists what one needs for it: state, action, reward, state, action.

- `update(Q, s, a, r, t, b, done, lr, gamma)` changes the table $Q$, $(S, A)$, in place after one step. If the step ended the game, nothing comes after it, and the term with $\gamma$ is left out.
- `sarsa(play, start, S, A, games, lr, gamma, eps, rng)` begins with zeros and plays so many games. `play(s, a, rng)` makes a step and returns `(t, r, done)`. `choose(Q, s, eps, rng)` picks an action. Return the table.

### Example

Every step costs 1, and a fall costs 100 and leads back to S. Both learn from 500 games. `route` draws the way without random steps, and `earn` plays on with the table as it is, with a random step in ten and then with none.

```python
for learner in (q_learning, sarsa):
    Q = learner(cliff, 24, 32, 4, 500, 0.1, 1.0, 0.1, np.random.default_rng(0))
    print(learner.__name__)
    print(route(Q))
    for eps in (0.1, 0.0):
        won = earn(Q, eps, np.random.default_rng(1))
        print(f"  random {eps:.0%}: earns {won:.1f}")
```

```text output
q_learning
........
........
>>>>>>>v
S######G
  random 10%: earns -34.1
  random 0%: earns -9.0
sarsa
........
>>>>>>>v
^......v
S######G
  random 10%: earns -15.6
  random 0%: earns -11.0
```

### Rules

- The action $b$ that `update` learns from is the one that the player then takes. So it is chosen once, *before* the table is changed.
- One call of `choose` at the start of each game, and one after each step that did not end it.
- If `done` is true, `b` says nothing and may be anything.

### Hints

<details>
<summary>Hint 1: the order of things</summary>

In Q-learning, one chooses at the top of the loop. Here, the next action is needed for learning before the next step begins. So where does the first action of a game come from, and what has to be carried over from one round to the next?

</details>

<details>
<summary>Hint 2: after the last step</summary>

There is no action after the end of the game. Do not call `choose` then, or the random numbers of the next game are others.

</details>

## Theory

### What the edge costs

With $\varepsilon = 0.1$ and four actions, a player on the edge steps down by chance once in 40 steps. A fall costs 100. So each square on the edge costs $100/40 = 2.5$ on top of the step itself. The way along the edge has six such squares, about 15 in total. One row further up, a single stumble does no harm, and the detour costs only 2. The best way for somebody who stumbles leads through the row above. SARSA has not computed any of this. It has fallen often enough.

### On-policy and off-policy

SARSA judges the player that it is. That is called *on-policy*. Q-learning plays one way and learns about another one, the player who always does the best: *off-policy*. Both are right, each for its own question.

If $\varepsilon$ shrinks to 0 during learning, the two questions become one, and SARSA too ends up on the edge. Without random steps, the edge is the best way.

## Explanation

The loop carries two things over, the state and the action. Whoever chooses anew at the top of the loop, after the table has changed, may take another action than the one that was learned from. On most steps nobody notices.

Which of the two to use depends on what happens after the learning. If the table is then used without random steps, Q-learning has the better answer. If mistakes made while learning are expensive, because a robot falls or a customer leaves, the careful one costs less.

SARSA's target depends on which action chance picks in the next state, and this adds noise. [One can average it out](rl-expected-sarsa).

## Afterwards

<details>
<summary>What is the difference between SARSA and Q-learning?</summary>

SARSA learns from the action that is really taken in the next state, Q-learning from the best one. So SARSA learns the worth of the player with its random steps, and Q-learning that of a player who makes none.

</details>

<details>
<summary>Why does SARSA keep away from the cliff?</summary>

It learns from its own falls. On the edge, a random step sometimes costs 100, and that stands in its table. One row above, it does not.

</details>

<details>
<summary>What do on-policy and off-policy mean?</summary>

On-policy: one learns the worth of the way one plays oneself. Off-policy: one plays one way, and learns the worth of another.

</details>
