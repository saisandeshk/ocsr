---
name: rl-epsilon-soft-mc-control
title: Play to the end, then judge every move (Monte Carlo control)
tags: [reinforcement-learning, exploration]
difficulty: Intermediate
---

## Statement

A game with one die. You roll as often as you like and add up. Stop, and you win your sum. But above 12, everything is lost. When should one stop? A player who knows nothing about dice can find out: play whole games, and after each one, look back at every move and note what came of it. This is *Monte Carlo control*. It needs no guess about the next state, only the end of the game.

The player keeps a table $Q$, $(S, A)$, with the mean result of each action in each state. It mostly takes the action with the best mean, and with the probability $\varepsilon$ any of them, so that no action is ever given up for good. Such a player is called *ε-soft*.

- `play(step, Q, eps, rng)` plays one game from state 0 and returns it as a list of `(state, action, reward)`. `choose(Q, s, eps, rng)` picks the action. `step(s, a, rng)` carries it out and returns the next state, the reward, and whether the game is over.
- `improve(Q, N, game, gamma)` changes both tables in place after a game. For each move, $G = r_t + \gamma r_{t+1} + \gamma^2 r_{t+2} + \dots$ is what came after it. $N$, $(S, A)$, counts how often each action was taken, and $Q$ is the mean of all $G$ so far:

$$N(s, a) \leftarrow N(s, a) + 1 \qquad\qquad Q(s, a) \leftarrow Q(s, a) + \frac{G - Q(s, a)}{N(s, a)}$$

- `learn(step, S, A, games, eps, gamma, rng)` starts with zeros in both tables, plays so many games, improves after each, and returns $Q$.

### Example

`roll` in the starter is the game with the die. Action 0 stops, action 1 rolls. The letters say what the player does at the sums 0 to 12, `s` for stop and `r` for roll. The number is what its first move is worth to it.

```python
for eps in (0.0, 0.1, 0.6):
    Q = learn(roll, 13, 2, 20_000, eps, 1.0, np.random.default_rng(0))
    letters = "".join("sr"[a] for a in Q.argmax(axis=1))
    print(eps, letters, Q[0].max().round(2))
```

```text output
0.0 sssssssssssss 0.0
0.1 rrrrrrrrsssss 8.43
0.6 rrrrrrrssssss 5.96
```

Without chance, the player stops at once, wins 0, and never learns that there is a die. With $\varepsilon = 0.1$, it finds the best rule: roll up to 7, stop from 8 on. The third one has learned something else, and is right.

### Rules

- The game always begins in state 0, and every game ends for sure.
- If a state and action come up several times in one game, each of them counts.
- `play` does not change the table. In `learn`, all chance comes from `rng`.

### Hints

<details>
<summary>Hint 1: in which direction?</summary>

What came after a move is its own reward and $\gamma$ times what came after the next move. So begin with the last one.

</details>

<details>
<summary>Hint 2: a mean without a list</summary>

The formula for $Q$ is a [mean that needs no list](rl-incremental-mean-estimation). Which of the two tables has to be changed first?

</details>

## Theory

### Every table is a new player

A game is played with the present table. After it, the table is a little different, and so is the player. The mean in $Q$ mixes results of all the players that it has been. That works because the change is always for the better: whoever takes the action with the higher $Q$ more often plays at least as well as before. As the player settles, the later games outweigh the early ones.

### It learns what is best for somebody who stumbles

$Q$ holds what came out of real games, with all the random moves in them. So the third player is right to stop at 7. Going on from 7 is worth 8.33 for somebody who then plays on without a mistake. For one who takes a random action 6 times in 10, it is worth less than the 7 that are on the table. The best *ε-soft* way to play is not the best way to play.

It costs, too. The first roll is worth 9.16 to a perfect player, and 8.52 to one with $\varepsilon = 0.1$, although both know the same rule. The 8.43 of the example is an estimate of the second number. This is why one lets $\varepsilon$ shrink as the player learns, or lets one player explore and [judges another](rl-offpolicy-mc-importance-sampling) by its games.

## Explanation

`improve` goes backward and keeps one running number. There is no list of returns per state, only the mean and the count.

[Q-learning](rl-alignment-tabular-q-learning) would find 9.16 with the same random moves: it asks what the *best* next action is worth, and not what the next one brought. Monte Carlo control believes only in results. That makes it slower if the games are long. But it never builds one guess on another, and it does not mind if the state leaves something out.

The first line of the example is the mistake that one makes only once. A table of zeros and no exploration: the first action wins 0, no other action has a better number, and nothing ever changes.

## Afterwards

<details>
<summary>How does Monte Carlo control learn from a game?</summary>

It plays to the end, and then goes back over all moves. For each, it takes the reward that came after it and mixes it into the mean for this state and this action.

</details>

<details>
<summary>What does ε-soft mean, and what is it good for?</summary>

Every action keeps a probability of at least ε divided by the number of actions, in every state. So each one is tried again and again, and none is given up because of one bad result.

</details>

<details>
<summary>Why can an ε-soft player learn another rule than the best one?</summary>

It learns from its own games, and its stumbles are part of them. A move that is only good if no mistake follows is worth less to it.

</details>
