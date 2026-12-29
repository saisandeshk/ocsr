---
name: algorithms-expert-weights
title: Almost as good as the best adviser, whom nobody knows in advance (multiplicative weights)
tags: [online algorithms, game theory, regret]
difficulty: Mastery
---

## Statement

Every day $n$ advisers tell you what to do, and in the evening you learn how much each advice would have cost. No assumption is made on the costs: they may be chance, or made by somebody who wants to harm you. Still you can do almost as well as the adviser who turns out to be the best at the end. This rule stands behind methods for online advertising, for boosting, and for solving games and linear programs.

Divide your money among the advisers. $L_i$ is the sum of all costs of adviser $i$ *so far*. The shares are

$$p_i = \frac{e^{-\varepsilon L_i}}{\sum_j e^{-\varepsilon L_j}}$$

with a step $\varepsilon > 0$. On the first day, all are equal. All costs lie between 0 and 1.

- `follow(losses, step)`: `losses` has the shape $(T, n)$, one row for each day. Returns an array of the same shape: the shares on each day, *before* the costs of that day are known.

The same rule finds out how to play a game. In a table $M$ of shape $(n, m)$, you choose a row and your opponent a column, at the same time, and you pay $M_{ij}$. Whoever always plays the same loses. So one mixes: row $i$ with probability $p_i$, column $j$ with probability $q_j$.

- `solve_game(M, rounds)`: plays the game `rounds` times against the worst opponent. In each round, the rows are the advisers, and the shares $p$ follow from the costs so far, with the step $\varepsilon = \sqrt{2 \ln n / \text{rounds}}$. The opponent sees $p$ and answers with the column $j$ for which $p$ pays most, $\sum_i p_i M_{ij}$, the first one if several are equal. Then row $i$ has the cost $M_{ij}$. Returns `(p, q)`: the mean of the shares over all rounds, of shape $(n,)$, and the share of rounds in which each column was the answer, of shape $(m,)$.

`bounds(M, p, q)` is given. It returns two numbers. With $q$, the opponent makes sure to get at least the first one, and with $p$, you make sure to pay no more than the second. The true value of the game lies between them.

### Example

First 2,000 days with 10 advisers. Until day 1,000 adviser 0 is good, and after that adviser 1 is, a little more. Then rock, paper, scissors with a changed rule: a win with rock counts twice. What should one play more often?

```python
rng = np.random.default_rng(0)
losses = rng.random((2000, 10))
losses[:1000, 0] *= 0.5
losses[1000:, 1] *= 0.3
p = follow(losses, step=np.sqrt(2 * np.log(10) / 2000))
print("paid", round((p * losses).sum(), 1), "best adviser",
      round(losses.sum(axis=0).min(), 1), "mean", round(losses.mean() * 2000, 1))
wins = np.array([[0, 0, 2], [1, 0, 0], [0, 1, 0]])  # rock, paper, scissors
M = (2 + wins.T - wins) / 4  # what the row pays, moved to 0 ... 1
for rounds in (100, 10_000):
    p, q = solve_game(M, rounds)
    print(rounds, p.round(2), q.round(2), np.round(bounds(M, p, q), 3))
```

```text output
paid 679.4 best adviser 630.6 mean 945.0
100 [0.26 0.49 0.25] [0.3 0.5 0.2] [0.475 0.504]
10000 [0.25 0.5  0.25] [0.25 0.5  0.25] [0.498 0.5  ]
```

Paper: half of the time. Rock has become more attractive, and one has to be prepared for it. The game is fair, with a value of 0.5.

### Rules

- Row 0 of the result of `follow` has the value $1/n$ everywhere, and the costs of the last day are not used.
- Sums of costs can become so large that $e^{-\varepsilon L}$ is 0 for *all* advisers. The shares have to be right even then, without any `nan`.
- For $n = 1$, the step is 0 and the only row has the share 1.
- `losses` and `M` are not changed.

### Hints

<details>
<summary>Hint 1: only differences count</summary>

What happens to the shares if the same number is subtracted from all $L_i$? Which number would you choose, so that the largest power becomes $e^0 = 1$?

</details>

<details>
<summary>Hint 2: what was known in the morning</summary>

`np.cumsum` adds up the costs including today's. The shares need the sums up to yesterday.

</details>

<details>
<summary>Hint 3: one round of the game</summary>

Four steps: shares from the sums so far, the column with the largest `p @ M`, take note of both, and add this column of $M$ to the sums.

</details>

## Theory

### How much worse than the best adviser?

Let $W_t = \sum_i e^{-\varepsilon L_i}$ after $t$ days, so $W_0 = n$. On one day with the costs $\ell_i$ and the shares $p_i$,

$$\frac{W_{t}}{W_{t-1}} = \sum_i p_i\, e^{-\varepsilon \ell_i} \;\le\; \sum_i p_i \Big(1 - \varepsilon \ell_i + \frac{\varepsilon^2}{2}\Big) \;\le\; e^{-\varepsilon\, p \cdot \ell \,+\, \varepsilon^2/2}$$

This uses $e^{-x} \le 1 - x + x^2/2$ for $x \ge 0$ and $\ell_i^2 \le 1$, and then $1 + x \le e^x$. After $T$ days, with $A$ as the sum of all that you have paid, $W_T \le n\, e^{-\varepsilon A + \varepsilon^2 T/2}$. On the other side, $W_T$ is at least the part of the best adviser, $e^{-\varepsilon L_{\text{best}}}$. Take the logarithm of both:

$$A - L_{\text{best}} \;\le\; \frac{\ln n}{\varepsilon} + \frac{\varepsilon T}{2} \;=\; \sqrt{2\,T \ln n} \quad \text{for } \varepsilon = \sqrt{\frac{2 \ln n}{T}}$$

This difference is called *regret*. For each day, it is $\sqrt{2 \ln n / T}$ and goes to 0. A thousand times as many advisers cost very little, because only the logarithm of $n$ counts.

### Why this solves the game

Let $r = \sqrt{2 \ln n / T}$. With the mean shares $\bar p$, the worst column costs at most what you have paid on average, since the opponent has given the worst answer in every single round. And this is at most $r$ more than the best fixed row would have paid against the columns that were played, whose mean is $\bar q$:

$$\max_j\, (\bar p M)_j \;\le\; \frac{A}{T} \;\le\; \min_i\, (M \bar q)_i + r$$

Always, $\min_i (M\bar q)_i \le \max_j (\bar p M)_j$. So the two sides come as close to each other as one likes. That proves von Neumann's *minimax theorem*: it is no disadvantage to have to announce one's own mix first, as long as one mixes in the best way.

## Explanation

The rule has a memory, but no opinion. It never drops an adviser completely, so it can return to one who gets better. If one follows the best adviser so far with all of one's money, an opponent can make exactly this one fail each time, and one pays 1 every day, while the best adviser pays at most $T/n$.

The sums are what breaks in practice. After a few thousand rounds with a large step, all powers are 0, and the division gives `nan`. With the smallest sum subtracted, the best adviser has the weight 1, and nothing can go wrong. It is the same trick as in a stable softmax. In fact this *is* a softmax of $-\varepsilon L$.

The proof uses the mean of all rounds. The shares of the last round are no solution: they keep turning around the best mix. Many programs that let two networks play against each other show the same turning, and take means for this reason.

A step that is too large follows every chance, and one that is too small learns too late. If one does not know $T$ in advance, a step that shrinks like $1/\sqrt t$ does almost as well.

## Afterwards

<details>
<summary>What does multiplicative weights promise, and what does it assume about the costs?</summary>

In total it pays at most about √(2 T ln n) more than the best single adviser. It assumes only that the costs lie between 0 and 1.

</details>

<details>
<summary>Why not always follow the adviser who was the best so far?</summary>

An opponent can make exactly this one fail each day. With shares, one failure hits only a part.

</details>

<details>
<summary>How can the same rule solve a game between two players?</summary>

Let the rows be the advisers and let the opponent give the worst answer in each round. The mean of the shares and the mean of the answers are close to the best mixes of both, and two bounds show how close.

</details>
