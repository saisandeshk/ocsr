---
name: unsupervised-em-algorithm
title: Nobody wrote down which coin it was (EM)
tags: [probability, clustering, expectation-maximization]
difficulty: Intermediate
---

## Statement

Two coins lie in a bag, and neither is fair. Three hundred times, somebody draws one, tosses it ten times, and writes down the number of heads, but not which coin it was. If you knew the coin for each row, you could compute how often each shows heads. If you knew that, you could say for each row which coin it probably was. You know neither.

The *EM algorithm* begins with a guess and goes around in this circle. There are $K$ coins. Coin $k$ is drawn with the share $\pi_k$ and shows heads with the probability $p_k$. In row $n$ there were $h_n$ heads in $m_n$ tosses.

- `expect(heads, tosses, shares, p)` returns the pair `(r, total)`. $r$ is $(N, K)$, the probability for each row that it was coin $k$, and `total` is a `float` that says how well the guess explains the notes:

$$r_{nk} = \frac{\pi_k\, p_k^{h_n} (1 - p_k)^{m_n - h_n}}{\sum_j \pi_j\, p_j^{h_n} (1 - p_j)^{m_n - h_n}}, \qquad \text{total} = \sum_n \ln \sum_j \pi_j\, p_j^{h_n} (1 - p_j)^{m_n - h_n}$$

- `maximize(heads, tosses, r)` returns new `(shares, p)`, both $(K,)$. Every row counts for each coin with its $r_{nk}$:

$$\pi_k = \frac{1}{N} \sum_n r_{nk}, \qquad p_k = \frac{\sum_n r_{nk} h_n}{\sum_n r_{nk} m_n}$$

- `em(heads, tosses, shares, p, rounds)` does both, `rounds` times, and returns `(shares, p, totals)`. `totals` is the list of the values that `expect` gave in each round.

`heads` and `tosses` are $(N,)$, whole numbers.

### Example

The coins show heads in 35 % and 75 % of the tosses, and the first one is drawn in 30 % of the rows. From most guesses, EM finds them. From one it does not.

```python
rng = np.random.default_rng(0)
first = rng.random(300) < 0.3
heads = rng.binomial(10, np.where(first, 0.35, 0.75))
tosses = np.full(300, 10)
half = np.array([0.5, 0.5])
for guess in ([0.4, 0.6], [0.7, 0.8], [0.5, 0.5]):
    shares, p, totals = em(heads, tosses, half, np.array(guess), 100)
    print(guess, shares.round(2), p.round(2), round(totals[0]), round(totals[-1]))
```

```text output
[0.4, 0.6] [0.3 0.7] [0.37 0.75] -2011 -1900
[0.7, 0.8] [0.3 0.7] [0.37 0.75] -2040 -1900
[0.5, 0.5] [0.5 0.5] [0.63 0.63] -2079 -1971
```

### Rules

- All guesses lie strictly between 0 and 1, and there are heads and tails in the notes.
- A row can have a million tosses, where the products are rounded to 0. The results must be right all the same.
- With 0 rounds, `em` returns the guess as it was and an empty list.
- No loop over the rows. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: logarithms with two axes</summary>

$h_n \ln p_k$ has a row for each $n$ and a column for each $k$. With `heads[:, None]`, NumPy makes the table. Which two terms are still missing?

</details>

<details>
<summary>Hint 2: a sum of numbers that do not exist</summary>

Subtract the largest logarithm of each row before you take `np.exp`. It cancels in $r$, and has to be added again to the total. This is [log-sum-exp](problem-155-stable-logsumexp).

</details>

## Theory

### Why the total never falls

Let $\theta$ be the guess, and $r$ what follows from it. For any other values $\theta'$, look at the function

$$B(\theta') = \sum_{n,k} r_{nk} \ln \frac{\pi'_k\, p'^{\,h_n}_k (1 - p'_k)^{m_n - h_n}}{r_{nk}}$$

A mean of logarithms is at most the logarithm of the mean, so $B(\theta') \le \text{total}(\theta')$ everywhere. And at the old guess they are *equal*, since there the fraction is the same number for all $k$. So $B$ is a lower bound that touches the total at $\theta$.

`maximize` goes to the highest point of $B$. Its sums separate the coins, which is why there is a simple formula. There the total is at least as high as $B$, and so at least as high as before. That is the whole proof, and it holds for every model with something hidden in it.

### Why it can stand still

"Never falls" is not "reaches the top". EM climbs the hill on which it was put down. With two equal coins, $r$ is one half in each row, both coins learn from the same numbers, and they stay equal forever. It is a flat place between two mountains, and there is nothing that would push it off.

## Explanation

The start with $(0.5, 0.5)$ returns one coin of 63 %, twice. The total of $-1971$ against $-1900$ shows that something is wrong, but only if one has another run to compare it with. So one begins from several random guesses and keeps the run with the largest total. Libraries call this `n_init`.

The numbers of the coins are not fixed. The start $(0.6, 0.4)$ finds the same coins in the other order. If you compare two runs, sort them first.

[Mixtures of normal distributions](problem-98-gmm-responsibility) are the same circle with another density, and [k-means](unsupervised-kmeans-assignment) is its hard version, where each row belongs entirely to one group. The same idea fills gaps in tables, and trains [hidden Markov models](hmm-state-posteriors).

A trap when there are more groups: one of them can shrink to a single row and explain it perfectly. For normal distributions the total then grows to infinity. More total is only better as long as every group has enough members.

## Afterwards

<details>
<summary>What are the two steps of the EM algorithm?</summary>

With the current guess, compute for each row how probable each hidden cause is. Then compute the guess anew, with every row weighted by these probabilities.

</details>

<details>
<summary>What does EM promise, and what not?</summary>

The likelihood never falls. It may stop at a place that is not the best one.

</details>

<details>
<summary>What happens if all groups are equal at the start?</summary>

They stay equal. Each row belongs to all of them equally, and all learn the same.

</details>
