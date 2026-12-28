---
name: rl-experience-replay-buffer
title: A million steps to learn from again (replay buffer)
tags: [reinforcement-learning, data-structures, memory]
difficulty: Intermediate
---

## Statement

A player that learns from each step once and then forgets it wastes its life. And the steps come in a bad order: a hundred in a row from the same room, all alike. A *replay buffer* mends both. It keeps the last million steps, and the network learns from a handful that is drawn at random from all of them.

A step is the state before, the action, the reward, the state after, and whether the game ended. The state after one step is the state before the next. So whoever stores both stores every state twice. With pictures as states, that is the difference between 28 and 56 gigabytes. You will store each state once.

Write a class `Replay`.

- `Replay(capacity, shape, dtype)` has room for `capacity` steps in arrays that are made once. A state has the given shape and type.
- `add(state, action, reward, done)` puts in one step. When all places are taken, the new step takes the place of the oldest one.
- `len(buffer)` is the number of steps from which one can learn at the moment. The newest step is only one of them if its game is over: the state after it has not come yet.
- `sample(n, rng)` draws `n` of these steps, all equally likely, each one put back after it was drawn. It returns a dict with the arrays `state` and `next_state`, $(n, \dots)$, and `action`, `reward` and `done`, $(n,)$.

### Example

Room for five steps. The states are single numbers here, 10 times the number of the game plus the number of the step.

```python
buffer = Replay(5, shape=(), dtype=np.int64)
for game, steps in ((1, 3), (2, 4)):
    for i in range(steps):
        buffer.add(10 * game + i, action=i, reward=0.5, done=i == steps - 1)
        print(10 * game + i, "is in,", len(buffer), "to learn from")
batch = buffer.sample(200, np.random.default_rng(0))
pairs = zip(batch["state"], batch["next_state"], batch["done"])
for s, t, done in sorted(set((int(s), int(t), bool(d)) for s, t, d in pairs)):
    print(f"{s} -> {'end' if done else t}")
```

```text output
10 is in, 0 to learn from
11 is in, 1 to learn from
12 is in, 3 to learn from
20 is in, 3 to learn from
21 is in, 4 to learn from
22 is in, 4 to learn from
23 is in, 5 to learn from
12 -> end
20 -> 21
21 -> 22
22 -> 23
23 -> end
```

After the sixth step, 22, the oldest one has been overwritten, and the newest one waits for its next state. So there are four.

### Rules

- If the game ended with a step, there is no state after it. `next_state` holds zeros there, and never the first state of the next game.
- Actions have the type `np.int64`, rewards `np.float32`, and `done` is boolean. States keep the type `dtype`.
- The arrays of a sample are copies: later calls of `add` do not change them.
- `capacity` is at least 2. `sample` is only called when `len(buffer)` is at least 1. All chance comes from `rng`.
- `add` and `sample` take no longer for a full buffer of a million steps than for an empty one.

### Hints

<details>
<summary>Hint 1: a ring</summary>

Count all steps that have ever been added. The step number $i$ (from 0) belongs at the place $i \bmod$ `capacity`. Then the oldest one is overwritten by itself.

</details>

<details>
<summary>Hint 2: which steps are complete?</summary>

The state after step $i$ stands at the place of step $i + 1$. Which is the only step for which that place holds something else, or nothing?

</details>

<details>
<summary>Hint 3: draw numbers of steps, not places</summary>

The steps that one can learn from have numbers without a gap, from the oldest one that is left to the newest complete one. Draw from those with `rng.integers`, and take the remainder afterward.

</details>

## Theory

### Why draw at random?

A network that learns from 50 steps of the same corridor forgets the kitchen. The gradients of neighbors point in the same direction, and the average over a batch averages nothing. Drawn from a million steps, the 32 steps of a batch come from 32 different moments, and from hundreds of versions of the player. Each step is used several times on average before it falls out of the buffer.

This works only for methods that can learn from the steps of an older player, such as [Q-learning](rl-alignment-tabular-q-learning), which asks for the best next action and not for the one that was taken.

### The place where the ring closes

The dangerous place is right behind the newest step. There stands the *oldest* one, from a game a million steps ago. Whoever takes it for the state after the newest step teaches the network that one gets from here to there. It happens once in a million draws, there is no error message, and the network becomes a little worse for no visible reason. The end of a game is the same trap in a smaller form.

## Explanation

The class counts steps and computes places from the count. That makes both questions short: how many are left is `min(added, capacity)`, and the oldest one is `added` minus that.

If the newest step is not the end of a game, it is left out. All others have their next state in the buffer. When the oldest step is overwritten, it is gone completely, and the step before it was gone already.

Real buffers for games go one step further. A state there is a [stack of four pictures](rl-atari-games), and three of them are in the state before as well. They store single pictures and put the stack together when they draw: 7 gigabytes for a million steps, and not 56.

The arrays are made at the beginning, so that the memory is taken once. A list of a million small arrays costs more, is spread all over the memory, and shows only after hours that it does not fit.

## Afterwards

<details>
<summary>What are the two things that a replay buffer is good for?</summary>

Each step can be learned from several times. And a batch holds steps from many different moments, so they are not all alike.

</details>

<details>
<summary>What goes wrong if one takes the entry behind the newest step for its next state?</summary>

The buffer is a ring, and there stands the oldest step, from a completely different place. The network learns a step that never happened, and no error says so.

</details>

<details>
<summary>Which methods can learn from a replay buffer?</summary>

Those that are off-policy. The steps come from older versions of the player, so the method must not need the steps of the present one.

</details>
