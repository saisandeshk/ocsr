---
name: rl-alignment-value-iteration-mdp
title: Plan backwards from the reward
tags: [reinforcement-learning, dynamic-programming]
difficulty: Intermediate
---

## Statement

If you know a small world completely, you need not learn anything in it. You can compute the best way to act, from every place at once. The idea is old and simple: suppose you already knew what each place is worth, if one acts well from there on. Then choosing is no problem: take the action that leads to the best worth. And if you do not know it yet, guess, choose, correct the guess, and repeat.

There are $S$ states and $A$ actions. `P` is $(S, A, S)$: `P[s, a, t]` is the probability to land in $t$ if one takes the action $a$ in $s$. `R` is $(S, A)$, the reward for that. The worth of an action is the reward plus the [discounted](rl-compute-discounted-return) worth of where one lands:

$$Q(s, a) = R(s, a) + \gamma \sum_t P(s, a, t)\, V(t) \qquad\qquad V(s) = \max_a Q(s, a)$$

- `action_values(V, P, R, gamma)` returns $Q$, $(S, A)$, for given values $V$, $(S,)$.
- `plan(P, R, gamma, tolerance=1e-8)` starts with $V = 0$ and repeats both equations until no value changes by more than `tolerance`. It returns three things: the values $(S,)$, the best action for each state $(S,)$, the first one if several are equally good, and the number of rounds, with the last one counted too.

### Example

A corridor with five places. On the right end, there is a reward of 10, on the left end one of 2. One can go left or right, and one step in ten goes the wrong way. Whoever has reached an end stays there without further reward.

```python
S = 5
P, R = np.zeros((S, 2, S)), np.zeros((S, 2))
for s in range(1, S - 1):
    for a, step in enumerate((-1, 1)):
        P[s, a, s + step], P[s, a, s - step] = 0.9, 0.1
R[1], R[S - 2] = [0.9 * 2, 0.1 * 2], [0.1 * 10, 0.9 * 10]
P[0, :, 0] = P[S - 1, :, S - 1] = 1.0
for gamma in (0.9, 0.3):
    V, best, rounds = plan(P, R, gamma)
    print(gamma, V.round(2), best[1:-1], rounds)
```

```text output
0.9 [0.   7.13 8.56 9.77 0.  ] [1 1 1] 24
0.3 [0.   1.88 2.51 9.08 0.  ] [0 1 1] 11
```

### Rules

- $0 \le \gamma < 1$, and every row `P[s, a]` adds up to 1.
- No loop over states or actions.
- `P`, `R` and `V` are not changed.

### Hints

<details>
<summary>Hint 1: three axes and a vector</summary>

`P @ V` adds up over the last axis of `P`. What shape has the result?

</details>

<details>
<summary>Hint 2: what comes last</summary>

The best action belongs to the final values. Compute $Q$ once more from them, or keep it from the last round.

</details>

## Theory

### Why it ends

Take two guesses for $V$ that differ by at most $\delta$ in every state. After one round, they differ by at most $\gamma \delta$: the sum is an average, which never makes a difference larger, and then comes the factor $\gamma$. So every round brings any guess closer to the true values by this factor. After $k$ rounds, the error is $\gamma^k$ times what it was at the start.

It also follows how good the result is. If the last round has changed nothing by more than $\tau$, the values are at most $\frac{\gamma}{1 - \gamma}\,\tau$ away from the truth. With $\gamma = 0.99$, that is a hundred times the tolerance.

### How far does it look?

After $k$ rounds, $V$ holds the best that one can get in $k$ steps. News of a reward travels backwards through the world by one step in each round. That is why the method is a kind of planning from the goal to the start.

## Explanation

With $\gamma = 0.3$, the player beside the small reward takes it, since the large one is two steps away and counts for little by then. Nothing about the world has changed, only the patience.

The work of a round is $S \cdot A \cdot S$ multiplications. In most worlds, an action leads to a handful of states, and one stores only those.

For a world with more states than can be listed, a network takes the place of the table $V$, and playing takes the place of $P$. The equations stay the same. This is what the first programs that learned to play Atari games did.

[Dijkstra's algorithm](sheet-dijkstra-shortest-paths) solves the special case in which every action leads to one certain place and every step costs something.

## Afterwards

<details>
<summary>What does value iteration need to know, and what does it compute?</summary>

All probabilities and rewards of the world. It computes what each state is worth if one acts well from there on, and so the best action everywhere.

</details>

<details>
<summary>Why does value iteration always come to an end for a discount below 1?</summary>

Each round brings any two guesses closer together by the factor of the discount. So the error shrinks like its powers.

</details>
