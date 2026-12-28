---
name: rl-alignment-reward-modeling-bradley-terry
title: A ranking out of duels
tags: [evaluation, preferences, statistics]
difficulty: Intermediate
---

## Statement

Which of twenty language models is the best? People get two answers to their question, without knowing who wrote them, and say which one they like better. After a hundred thousand such duels, one wants a ranking. Counting victories is not fair: whoever was mostly paired with weak opponents looks strong. The model of Bradley and Terry from 1952 takes that into account.

Every player has a *strength* $p_i > 0$, and player $i$ beats player $j$ with the probability

$$\frac{p_i}{p_i + p_j}$$

Look for the strengths that make the observed duels as likely as possible. They can be found by repeating one step. With $w_i$ as the number of victories of $i$, and $n_{ij}$ as the number of duels between $i$ and $j$,

$$p_i \leftarrow \frac{w_i}{\sum_{j \ne i} \frac{n_{ij}}{p_i + p_j}}$$

for all players at once, and then divide all strengths by their geometric mean, so that they do not run away.

- `strengths(wins, steps=1000)` gets a table $(n, n)$, where `wins[i, j]` says how often $i$ has beaten $j$. It begins with a strength of 1 for all, does so many steps and returns the strengths, $(n,)$.
- `ratings(strengths)` turns them into the numbers known from chess, $1000 + 400 \log_{10} p_i$.
- `chance(ratings, i, j)` returns the probability that $i$ beats $j$, from the ratings alone, as a `float`.

### Example

Anna has won most of her duels, all against the weakest player. Ben has won fewer, against the strongest one.

```python
names = ["Anna", "Ben", "Cleo", "Dan"]
wins = np.array([[0, 0, 2, 18], [0, 0, 12, 0], [4, 8, 0, 9], [2, 0, 1, 0]])
r = ratings(strengths(wins))
for i in np.argsort(-r):
    won, lost = wins[i].sum(), wins[:, i].sum()
    print(f"{names[i]:5} {r[i]:5.0f}   won {won} of {won + lost}")
print(round(chance(r, 1, 0), 2))
```

```text output
Ben    1185   won 12 of 20
Cleo   1114   won 21 of 36
Anna   1029   won 20 of 26
Dan     672   won 3 of 30
0.71
```

### Rules

- The diagonal of `wins` is 0. Every player has won and lost at least once, and through the duels, all are connected.
- Pairs that never met have $n_{ij} = 0$ and add nothing.
- `wins` can hold whole numbers and is not changed.

### Hints

<details>
<summary>Hint 1: a table of duels</summary>

`wins + wins.T` says how often each pair has met. The sums $p_i + p_j$ for all pairs are a table too, from `p[:, None] + p`.

</details>

<details>
<summary>Hint 2: the geometric mean</summary>

It is $e$ to the power of the mean of the logarithms.

</details>

<details>
<summary>Hint 3: back from the ratings</summary>

Put $p = 10^{(r - 1000)/400}$ into the fraction and divide by $p_i$. What is left depends on the difference of the two ratings only.

</details>

## Theory

### Where the step comes from

For the best strengths, the derivative of the logarithm of the probability is 0. For player $i$, that means

$$w_i = \sum_{j \ne i} n_{ij}\, \frac{p_i}{p_i + p_j}$$

On the left are the victories that were counted, on the right those that the strengths would predict. So in the best solution, everybody has won exactly as often as expected against these opponents. Solved for the $p_i$ in front, this is the step. Each step makes the observed duels more likely, and it ends at the best solution.

### The same model twice

With $r_i = \ln p_i$, the probability becomes $\sigma(r_i - r_j)$. That is precisely the model behind the [loss for a reward model](lm-reward-model-loss). There, a network computes the strength of an answer it has never seen. Here, every player has a number of its own.

## Explanation

Only differences of ratings mean something. If all of them get 100 points more, no probability changes. The 1000 is a habit, and so are the 400: they say that 400 points more mean odds of 10 to 1.

Ratings from few duels are uncertain. One draws the duels again [with replacement](math-bootstrap-confidence-intervals) a thousand times and looks at how much the ratings move. Public rankings of language models show these ranges, and often the first five places are not told apart by them.

A ranking has only one dimension. If A beats B, B beats C and C beats A, no strengths can say so. And what people like better is not always what is right: long, friendly and well-formatted answers win duels too.

If somebody has never lost, the best strength is infinite. The rules exclude it. In practice, one adds a small number of made-up duels for each pair.

## Afterwards

<details>
<summary>Why is the share of victories a bad ranking?</summary>

It depends on the opponents. Whoever meets only weak ones wins often. The model of Bradley and Terry takes the strength of the opponents into account.

</details>

<details>
<summary>What does a difference of 400 rating points mean?</summary>

Odds of 10 to 1 for the stronger one. Only differences mean something, not the numbers themselves.

</details>
