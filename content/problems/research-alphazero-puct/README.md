---
name: research-alphazero-puct
title: Look where it is promising, and play what you looked at most (AlphaZero)
tags: [reinforcement-learning, research, search]
difficulty: Advanced
---

## Statement

AlphaZero learned chess, shogi and Go from nothing but the rules. Half of it is a network that looks at a position and says which moves seem good and who is ahead. The other half is a search that makes something better out of this. Even with a network that knows nothing at all, the search finds good moves. With a good one, it finds excellent ones, and the network learns from them.

The search builds a tree of positions. For each move $a$ of a known position it keeps the number of visits $N_a$, the sum of the results $W_a$, and what the network thinks of the move, $P_a$. A *simulation* walks down from the root. At each known position it takes the move with the largest

$$\frac{W_a}{\max(N_a, 1)} + c \, P_a \, \frac{\sqrt{1 + \sum_b N_b}}{1 + N_a}$$

The first part prefers what has worked, the second what was looked at little. When the walk comes to a position that is not in the tree yet, that one is added, and the network's value for it is the result. If the game is over there, the result is known without the network. Then the result goes back up all the way, and $N$ and $W$ of each move on it are updated.

What is good for one player is bad for the other. So the result changes its sign with each step back up.

Write three functions.

- `puct(W, N, P, c)` returns the numbers above for all moves of a position, $(A,)$.
- `search(root, net, simulations, c)` returns the visits $N$ of the moves of the root, $(A,)$, after so many simulations. Before the first one, the root is in the tree already. `net(state)` returns `(P, v)`: the array for the moves in the order of `moves(state)`, and the value for the player whose turn it is, from -1 to 1.
- `policy(N, tau)` turns visits into probabilities: proportional to $N_a^{1 / \tau}$. With $\tau = 1$ these are the shares, and with a small $\tau$ nearly everything goes to the most frequent move.

The game is Nim, and it is given: some heaps of stones, and each player takes as many as they want from one heap. Whoever takes the last stone wins. `moves(state)` lists the moves, and `play(state, move)` returns the next position. Whoever has no move left has lost: their value is -1.

### Example

`blind` knows nothing: all moves are equally good, and the value is always 0. The only winning move for the heaps 3, 4 and 5 is to take two stones from the first.

```python
def blind(state):
    n = len(moves(state))
    return np.full(n, 1 / n), 0.0

for simulations in (50, 1000, 4000):
    N = search((3, 4, 5), blind, simulations, c=1.5)
    heap, stones = moves((3, 4, 5))[N.argmax()]
    print(f"{simulations}: take {stones} from heap {heap},"
          f" {N.max() / N.sum():.0%} of the visits")
visits = np.array([10, 30, 60])
print(policy(visits, 1.0), policy(visits, 0.1).round(3))
```

```text output
50: take 5 from heap 2, 26% of the visits
1000: take 2 from heap 0, 81% of the visits
4000: take 2 from heap 0, 95% of the visits
[0.1 0.3 0.6] [0.    0.001 0.999]
```

### Rules

- Of several moves with the same number, take the first.
- Positions are tuples, and the tree is a dictionary with one entry for each position, also if several ways lead to it.
- `root` has at least one move. The visits add up to `simulations`.
- For `policy`, `tau` can be as small as 0.001, without an overflow. At least one $N_a$ is above 0.

### Hints

<details>
<summary>Hint 1: a function that calls itself</summary>

`visit(state)` returns the value of a position for the player whose turn it is there. If it is over: -1. If it is new: add it, and return what the network says. Otherwise: choose a move, and the result is `-visit(next)`.

</details>

<details>
<summary>Hint 2: large powers</summary>

$60^{1000}$ is no number for a computer. $\exp(1000 \cdot \ln 60 - 1000 \cdot \ln 60)$ is 1. So take logarithms, and subtract the largest one before `np.exp`.

</details>

## Theory

### Why visits, and not the best mean?

A move that was tried once and won has the mean 1. That is luck. A move with many visits has stayed good while the search looked at it again and again, and at the best answers to it. So one plays the move with the most visits. It is the more honest number.

Its share also grows by itself: a promising move is looked at more often, below it the tree gets deeper, and if a refutation is found, its mean falls and the visits go elsewhere.

### How it learns

After each game, the network is trained on two things: to say in advance the shares of the visits that the search has found, and to say who has won. The next search begins with a better network. So the search is a teacher that is always a little better than its pupil, and both improve together.

## Explanation

With 50 simulations the search is still blind, with 1,000 it has the right move, and with 4,000 it is sure. It has never been told what a good position in Nim is. All that it knows comes from the ends of games deep in the tree.

At the root, AlphaZero adds some noise to $P$: a quarter of it is random. Otherwise a move that the network thinks little of would never be looked at, and it would never learn that it was wrong. In the first moves of a game it draws from `policy(N, 1)`, so that not all games are the same, and later it plays the best one.

The same search is used for things that are no games: for proofs, for chemical reactions, and for [the steps of an argument](research-tot-select-top-b). What is needed is a list of possible steps and something that says how promising a state is.

## Afterwards

<details>
<summary>What decides which move AlphaZero's search looks at next?</summary>

The mean result of the move so far, and a bonus that is large if the network likes the move and it was looked at little.

</details>

<details>
<summary>Why does one play the move with the most visits and not the one with the best mean?</summary>

A good mean can come from a single lucky visit. Many visits mean that the move stayed good while the search looked for answers to it.

</details>
