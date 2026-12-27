---
name: research-preference-probability
title: "A ranking from who beat whom"
tags: [preferences, rlhf, evaluation, research-papers]
difficulty: Advanced
---

## Statement

On public leaderboards for chat models, people see two answers and vote for one. In the end there is a table of who beat whom, how often. How do you get a ranking out of it? The share of won games is not fair: whoever only met weak opponents looks strong. The Bradley-Terry model gives each player a rating so that the difference explains the results:

$$P(a \text{ beats } b) = \frac{1}{1 + e^{-(r_a - r_b)}}$$

**The probability.** `preference_probability(r_a, r_b)` returns it for two numbers, as a `float`.

**The ratings.** `fit_ratings(wins, rounds=2000)` takes a table `(K, K)`, in which `wins[i, j]` says how often `i` has beaten `j`. It returns the ratings `(K,)` that make these results most likely, shifted so that their mean is 0. Work with the strengths $s_i = e^{r_i}$, start with 1 for everybody, and repeat this for `rounds` rounds, all players at once:

$$s_i \leftarrow \frac{W_i}{\sum_{j} \dfrac{n_{ij}}{s_i + s_j}}$$

$W_i$ is the number of games that $i$ has won, and $n_{ij}$ the number of games between $i$ and $j$.

### Example

A beat B in 3 of 4 games, and B beat C in 3 of 4. A and C have never met. Still the ratings say what to expect: A is ahead of B by $\log 3$ and B of C by the same, so A should win 9 of 10 games against C.

```python
wins = np.array([[0, 3, 0],
                 [1, 0, 3],
                 [0, 1, 0]])
r = fit_ratings(wins)
print(r.round(3))
print(round(preference_probability(r[0], r[2]), 3))
```

```text output
[ 1.099 -0.    -1.099]
0.9
```

### Rules

- Nobody plays against themselves, so the diagonal is 0. Some pairs may have no games.
- Everybody has won and lost at least once, and all are connected through games. Otherwise some rating would be infinite.
- `preference_probability` does not overflow for differences in the thousands.
- After each round, strengths may be divided by a common factor. Only their ratios matter.

### Hints

<details>
<summary>Hint 1: sums over the table</summary>

A row of `wins` belongs to the winner. How do you get $W_i$ from it? And how do you get the number of games $n_{ij}$ from the table and its transposed?

</details>

<details>
<summary>Hint 2: all pairs at once</summary>

You need $s_i + s_j$ for all pairs, a table `(K, K)`. With which shapes does broadcasting make it from one vector?

</details>

<details>
<summary>Hint 3: back to ratings</summary>

In the end, $r_i = \log s_i$. How do you move them so that their mean is 0, and why does that change no probability?

</details>

## Theory

### What holds at the end

If a round changes nothing any more, then for each player

$$W_i = \sum_j n_{ij}\, \frac{s_i}{s_i + s_j}$$

On the left is the number of games that $i$ has won. On the right is the number that $i$ should have won according to the ratings. So the best ratings are those for which every player has won exactly as often as expected. The same condition comes out if you set the gradient of the likelihood to 0. And each round makes the likelihood larger, so nothing can go wrong with a step size: there is none.

## Explanation

`wins + wins.T` counts the games, and `s[:, None] + s` holds the sums for all pairs. On the diagonal the number of games is 0, so nothing has to be left out by hand.

Chess has used the same idea for decades. The Elo number is this rating on another scale: 400 points are a factor of 10 in the odds, so $\text{Elo} = 400 \cdot r / \ln 10$. In chess the ratings move a little after each game. Here all games are used at once, and their order does not matter. Leaderboards for language models started with the first and changed to the second.

Reward models are trained with the same formula. There, the rating is not a number for each player but [the output of a network](lm-reward-model-loss) for each answer.

## Afterwards

<details>
<summary>Why is the share of won games a bad ranking?</summary>

It depends on whom one has played against. Ratings take the strength of the opponents into account.

</details>

<details>
<summary>What holds for each player when the ratings of the Bradley-Terry model fit best?</summary>

The number of games won is exactly the number that the ratings predict.

</details>

<details>
<summary>How can two players be compared who have never met?</summary>

Through others. Differences of ratings add up along a chain of games.

</details>
