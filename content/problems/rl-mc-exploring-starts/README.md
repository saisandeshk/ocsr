---
name: rl-mc-exploring-starts
title: Begin anywhere, with any move (exploring starts)
tags: [reinforcement-learning, exploration, games]
difficulty: Intermediate
---

## Statement

A heap of matches lies on the table. Two players take one, two or three in turn. Whoever has to take the last one loses. Is there a trick? You will let a program find it by playing against itself.

To learn, it has to see every situation, and to try every move in it. One way is to [err now and then](rl-epsilon-soft-mc-control) while playing. But then it learns how to play against somebody who errs. In a game on a table there is a cleaner way: put any number of matches there, make any first move, and from then on let both sides play as well as they can. This is called *exploring starts*.

The program keeps the mean result of each move. `Q[s, a]` is the mean for taking `a` matches when `s` are left: 1 for a win of the player who takes them, and $-1$ for a loss. The best move at `s` is the one with the largest `Q[s, a]` among those that are allowed.

- `finish(Q, s, a)` plays one game to its end. The first move takes `a` of `s` matches. After that, both sides take the best move of the table. Return the list of all moves as pairs `(s, a)`, where `s` is the number of matches before the move.
- `learn(n, games, rng)` starts with a table of the shape $(n + 1, 4)$ from `empty_table(n)`, which has 0 for each move that is allowed and $-\infty$ for all others. For each game it draws the start, `s = rng.integers(1, n + 1)` and then `a = rng.integers(1, min(3, s) + 1)`, plays the game, and mixes the result of *every* move of it into its mean. Return the table.

### Example

After 2,000 games, what does it do with 1 to 12 matches?

```python
Q = learn(12, 2000, np.random.default_rng(0))
print("matches:", *(f"{s:3}" for s in range(1, 13)))
print("take:   ", *(f"{a:3}" for a in Q[1:].argmax(axis=1)))
print("result: ", *(f"{q:3.0f}" for q in Q[1:].max(axis=1)))
print(finish(Q, 12, 3))
```

```text output
matches:   1   2   3   4   5   6   7   8   9  10  11  12
take:      1   1   2   3   1   1   2   3   2   1   2   3
result:   -1   1   1   1  -1   1   1   1  -1   1   1   1
[(12, 3), (9, 2), (7, 2), (5, 1), (4, 3), (1, 1)]
```

Look at what is left after each winning move: always 9, 5 or 1. Nobody has told it.

### Rules

- The two players have the same table. The results of the moves of one game alternate: the last move is a loss, the one before it a win, and so on.
- If several moves are equally good, the smallest one is taken.
- `Q[s, a]` is the mean over all games in which this move was made, wherever in the game that was. A move that was never made keeps its 0.
- `finish` does not change the table.

### Hints

<details>
<summary>Hint 1: the end of a game</summary>

Which move ends a game, and what is its result? Then go backward. What happens to the result from one move to the one before it?

</details>

<details>
<summary>Hint 2: what else has to be counted</summary>

A [mean without a list](rl-incremental-mean-estimation) needs to know how many results are in it already. You need a second table for that.

</details>

<details>
<summary>Hint 3: moves that are not allowed</summary>

With $-\infty$ in their places, `argmax` never picks them, and it returns the first of several equal ones.

</details>

## Theory

### Why not always begin with 12?

If both sides always take the move that looks best, and every game begins with the full heap, the same few games come again and again. Try it: after 5,000 such games, some situations were seen two or three times, and some moves in them only once. What the table says there is not worth much, and a player who meets a stranger will get there.

With exploring starts, each pair of a situation and a move is the beginning of at least one game in 36 on average, for as long as you play. No pair is forgotten. And no random move happens *inside* a game. So the results are those of two players who make no mistakes, as far as the table knows.

### Knowledge comes from the end

With 1 match left, the result is certain. With 2 to 4, one move leaves 1, and wins. Once the table knows this, 5 is lost: whatever one takes, the other one gets 2, 3 or 4. The knowledge walks backward through the game, four matches at a time, as in [planning](rl-alignment-value-iteration-mdp). Only that here nobody has written down the rules.

## Explanation

The two players are one table. What is good for one is bad for the other, so the sign turns with every step back. To forget that is the most common mistake with games for two, and the player then helps its opponent.

Exploring starts need a world that can be put into any situation: a board, a simulator, a level of a game. A robot in a kitchen cannot begin in the middle of a fall, and a clinic cannot begin with any patient and any treatment. There, one has to explore on the way.

Look at the situations 1, 5 and 9. All moves lose there, and the table takes the one that looked the least bad. Against a perfect opponent it makes no difference.

## Afterwards

<details>
<summary>What are exploring starts, and what do they replace?</summary>

Each game begins in a random situation with a random first move, and from there on everybody plays as well as possible. Every move in every situation gets its turn, without random moves during the game.

</details>

<details>
<summary>When can one not use exploring starts?</summary>

When the world cannot be put into any situation one likes. With a real robot or real patients, one has to begin where one is.

</details>

<details>
<summary>Two players learn with one table. What has to happen to the result from move to move?</summary>

Its sign turns. A win for the one who made the last move is a loss for the one who moved before.

</details>
