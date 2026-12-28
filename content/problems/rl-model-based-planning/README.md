---
name: rl-model-based-planning
title: Practice in the head (Dyna-Q)
tags: [reinforcement-learning, q-learning, planning]
difficulty: Intermediate
---

## Statement

A robot that walks into a wall needs seconds for it, and each step wears it out. Thinking costs nothing. So let it remember what each step did: from here, with this action, I came there. These notes are a *model* of the world. Between two real steps, it can go through many remembered ones again, and learn from them as if they had happened now.

This is *Dyna-Q*. In a world without chance, one entry for each pair of state and action is enough for the model.

- `dyna_q(play, start, S, A, games, planning, lr, gamma, eps, rng)` plays so many games from `start` and returns the table $Q$, $(S, A)$, which begins with zeros, and a list with the number of real steps of each game.

For each real step:

1. `a = pick(Q, s, eps, rng)`, then `t, r, done = play(s, a)`, and `update(Q, s, a, r, t, done, lr, gamma)`, the step of [Q-learning](rl-alignment-tabular-q-learning).
2. Write `(t, r, done)` into the model under `(s, a)`.
3. `planning` times: draw one of the pairs that the model knows, each with the same probability, and call `update` with what the model says about it.

### Example

A maze from S to G. The only reward is 1 at the goal. Ten robots learn in 30 games. How many steps do they need on average?

```python
print("game      ", *(f"{g:4}" for g in (1, 2, 3, 5, 10, 30)))
for planning in (0, 5, 50):
    runs = []
    for seed in range(10):
        rng = np.random.default_rng(seed)
        Q, steps = dyna_q(maze, 18, 54, 4, 30, planning, 0.1, 0.95, 0.1, rng)
        runs.append(steps)
    mean = np.mean(runs, axis=0)[[0, 1, 2, 4, 9, 29]]
    print(f"{planning:2} in mind", *(f"{m:4.0f}" for m in mean))
```

```text output
game          1    2    3    5   10   30
 0 in mind  917  698  261  205  192   18
 5 in mind 1037  144   51   22   17   17
50 in mind 1094   41   16   16   16   16
```

The first game is luck for all of them, since nobody knows yet that there is a goal. The shortest way has 14 steps. With 50 updates in the head, a robot comes close to it in its third game. Without any, that takes thirty games.

### Rules

- To draw a pair, number the pairs in the order in which they were first tried, and take `rng.integers` of their number. Nothing else takes numbers from `rng` than `pick` and these draws.
- The pair of the real step is in the model already when the planning begins.
- `play` is called once for each real step, and never for planning.

### Hints

<details>
<summary>Hint 1: a dict and a list</summary>

A dict finds the entry of a pair at once, but cannot give you its fifth key without going through the others. Keep the pairs in a list as well, and add one only when it is new.

</details>

<details>
<summary>Hint 2: what does a remembered step need?</summary>

The same as a real one: `s`, `a`, `r`, `t` and `done`. If you forget `done`, the goal gets a future that it does not have.

</details>

## Theory

### Why one game is enough

After the first game, a robot without a model has learned one thing: the last step before the goal is worth something. Each further game carries this knowledge back by about one square. The shortest way has 14 steps, so it takes many games.

In the head, the same happens without walking. A remembered step next to a square that has a value gives a value to its own square, and then the one before it can learn. After enough draws, the value has spread over all squares that were ever seen. In the limit, this is [value iteration](rl-alignment-value-iteration-mdp) on the remembered part of the map.

### What is the difference to a store of old steps?

Here, hardly any. [Experience replay](rl-experience-replay-buffer) also learns from old steps again. A model can do more. One can ask it what an action would do that was not taken at this moment, look several steps ahead, or sum over all outcomes if there is chance. And it can answer for states it has never seen, if it is a network that has learned how things move.

## Explanation

The robot learns only from the world, or from what the world once said. That is why a wrong model is dangerous: the table then learns with great diligence what is not true. If somebody puts a wall into the known way, the robot plans 50 times per step along the way that no longer exists. It has to run into the wall itself until the entry is corrected, and it will not notice at all if a *better* way opens elsewhere. A remedy is to add a small bonus in the head for pairs that were not tried for a long time.

The price is computing: 50 updates for each step. It is worth it wherever a real step is more expensive than 50 updates. For a robot that is always so, for a game that runs a million times per second it never is.

## Afterwards

<details>
<summary>What does Dyna-Q do between two real steps?</summary>

It draws remembered pairs of state and action, looks up in its model what they led to, and learns from them as if they had happened now.

</details>

<details>
<summary>When is planning with a learned model worth it?</summary>

When real steps are expensive or slow compared with computing. It saves real steps and costs updates.

</details>

<details>
<summary>What happens if the world changes?</summary>

The model still says what used to be true, and planning teaches that. A blocked way is noticed when the robot runs into it. A new and better way is not noticed, unless something makes the robot try old pairs again.

</details>
