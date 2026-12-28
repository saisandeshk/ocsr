---
name: rl-alignment-tabular-q-learning
title: Learn the way without a map
tags: [reinforcement-learning, exploration]
difficulty: Intermediate
---

## Statement

With a map of a world, one can [compute](rl-alignment-value-iteration-mdp) the best way through it. Mostly there is no map. One can only walk, bump into things and remember what happened. *Q-learning* finds the best way all the same, from nothing but steps of the form "I was in $s$, did $a$, got $r$ and landed in $t$".

It keeps a table $Q$, $(S, A)$, with a guess for the worth of each action in each state. After each step, the guess moves a little towards what the step says:

$$Q(s, a) \leftarrow Q(s, a) + \eta\, \Big(r + \gamma \max_{b} Q(t, b) - Q(s, a)\Big)$$

If the step ended the game, nothing comes after it, and the term with $\gamma$ is left out.

- `choose(Q, s, eps, rng)` picks an action in state $s$: with the probability `eps` a random one, otherwise the best one, the first if several are equal. Draw `rng.random()` first. If it is below `eps`, the action is `rng.integers(A)`.
- `update(Q, s, a, r, t, done, lr, gamma)` changes the table in place after one step.
- `learn(play, start, S, A, games, lr, gamma, eps, rng)` begins with a table of zeros and plays so many games from the state `start`. `play(s, a, rng)` makes a step and returns `(t, r, done)`. A game goes on until `done`. Return the table.

### Example

A corridor from 0 to 5. At the right end is a reward of 1, every step costs 0.02, and one step in five slips and goes the other way. Nobody tells the player any of this.

```python
def play(s, a, rng):
    step = 1 if a == 1 else -1
    t = max(0, s + (step if rng.random() < 0.8 else -step))
    return t, 1.0 if t == 5 else -0.02, t == 5

rng = np.random.default_rng(0)
for games in (1, 20, 2000):
    Q = learn(play, 0, 6, 2, games, lr=0.1, gamma=0.95, eps=0.1, rng=rng)
    print(games, "games:", Q[:5].argmax(axis=1), Q[:5].max(axis=1).round(2) + 0.0)
```

```text output
1 games: [1 0 1 0 1] [0.  0.  0.  0.  0.1]
20 games: [1 1 1 1 1] [0.   0.09 0.26 0.47 0.82]
2000 games: [1 1 1 1 1] [0.6  0.68 0.76 0.83 0.96]
```

### Rules

- Every game comes to an end for sure, whatever the player does.
- Q-learning looks at the *best* action in the next state, also if the player takes another one there.
- `choose` returns an `int` and does not change the table.

### Hints

<details>
<summary>Hint 1: the end of a game</summary>

If a game is over, whatever stands in the table for the last state must not count. How can `done` turn off the second term?

</details>

<details>
<summary>Hint 2: two loops</summary>

The outer loop goes over the games, the inner one over the steps: choose, play, update, and move on to the next state.

</details>

## Theory

### Learning from a guess

The bracket is a [surprise](research-gae-td-residuals): what the step says the action is worth, minus what one thought. What the step says contains a guess itself, $\max_b Q(t, b)$. At the start, all guesses are wrong. But next to the end, the reward is real, so the guess there gets right first. From there, being right travels backwards from game to game.

With enough visits of every state and action, and steps $\eta$ that slowly shrink, the table comes to the true values. That is proved.

### Why take a random step now and then

The table starts with zeros. If the player always takes what looks best, it repeats the first way that worked and never sees a better one. With `eps` above 0, it tries everything again and again. The price is a random step now and then, also when it knows better. Many programs begin with a large `eps` and lower it.

The formula learns about the *best* way to act while the player acts differently. This is called learning *off-policy*. One could even learn from the games of somebody else.

## Explanation

In the example, the values fall with the distance from the reward, and after enough games, the best action is "right" in every place. With a single game, only the last place knows anything.

A table works for thousands of states. For images or texts, a network computes $Q$ from the state. Then a change for one state changes the others too, and the target moves with every step. The first program that learned Atari games from pixels needed two tricks against that: a copy of the network that is updated rarely, and a store of old steps that are used in random order.

Language models are not trained like this. There are 100,000 actions for each token, and a table or network with the worth of each has never worked well. There one changes the [probabilities](rl-policy-gradient) directly.

## Afterwards

<details>
<summary>What does Q-learning need to know about the world?</summary>

Nothing but single steps: where one was, what one did, the reward, and where one landed. The table learns the worth of every action from them.

</details>

<details>
<summary>Why does a learning player have to do something random now and then?</summary>

Otherwise it repeats the first way that worked, and never finds out whether another one is better.

</details>
