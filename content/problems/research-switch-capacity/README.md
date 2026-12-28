---
name: research-switch-capacity
title: How many seats does an expert need?
tags: [mixture-of-experts, probability]
difficulty: Intermediate
---

## Statement

In a [mixture of experts](txf-llmeng-mixture-of-experts), every expert has room for a fixed number of words in each batch. With $N$ words and $E$ experts, an even share would be $\frac NE$. If each expert gets exactly this many seats, the router is perfectly balanced, and still words are lost: by chance, some experts get a few more than their share and others a few less. So one adds spare seats. How many are enough?

The number of seats is $\frac NE$ times a *factor*, rounded up.

- `seats(words, experts, factor)` returns this number as an `int`.
- `lost_share(words, experts, factor)` returns the share of all words that find no seat, on average, if each word goes to any expert with the same probability $\frac1E$, independently of the others. Compute it exactly.
- `factor_for(words, experts, limit)` returns the smallest factor of the form 1.00, 1.01, 1.02, … for which at most the share `limit` is lost.

### Example

The words that are lost with 1, 1.25 and 2 times the even share, for a small batch and a large one.

```python
for words in (64, 4096):
    lost = [lost_share(words, 8, f) for f in (1.0, 1.25, 2.0)]
    print(f"{words:4} words:", "  ".join(f"{x:.2%}" for x in lost), end="  ")
    print("at most 0.1 % with", factor_for(words, 8, 0.001))
```

```text output
  64 words: 13.05%  4.53%  0.03%  at most 0.1 % with 1.76
4096 words: 1.65%  0.00%  0.00%  at most 0.1 % with 1.07
```

### Rules

- `words` is at most 10,000. Results are exact up to $10^{-9}$, so they cannot come from trying it out.
- `limit` is above 0.
- A factor that makes a whole number of seats is not rounded up any further: 64 words, 8 experts and a factor of 1.25 give 10 seats.

### Hints

<details>
<summary>Hint 1: the view of one expert</summary>

All experts are alike, so look at one. How likely is it that exactly $n$ of the $N$ words come to it? And how many of them find no seat?

</details>

<details>
<summary>Hint 2: from one expert to all words</summary>

The average number of words that one expert turns away, times $E$, divided by $N$.

</details>

<details>
<summary>Hint 3: large numbers</summary>

$\binom{4096}{512}$ does not fit into a float. With logarithms it is no problem: `math.lgamma(n + 1)` is $\ln n!$.

</details>

## Theory

### A binomial distribution

Each word comes to the expert with the probability $p = \frac1E$. So the number of its words has a binomial distribution, with the mean $Np$ and the standard deviation $\sqrt{Np(1 - p)}$. With $C$ seats, it turns away on average

$$\sum_{n > C} (n - C) \binom Nn p^n (1 - p)^{N - n}$$

### Why larger batches need fewer spare seats

The mean grows with $N$, and the spread only with $\sqrt N$. For 64 words and 8 experts, a load of $8 \pm 2.6$ is normal, a third up or down. For 4,096 words, it is $512 \pm 21$, four percent. So a factor of 1.25 is generous for a large batch and much too small for a small one.

That is one more reason why mixtures of experts are trained with very large batches.

## Explanation

The calculation assumes the best case: a router without favorites, and words that are independent. In reality, a text about cooking sends many words to the same expert, and the spread is larger. The result is the least that one needs.

Spare seats are not free. They are computed whether a word sits there or not, because the arrays have a fixed size. A factor of 2 means that half of the arithmetic in this layer is for nothing. Values from 1.25 to 2 are common in training. When the model answers people, one avoids the limit if one can.

With the factor given in percent, the rounding is a trap: $1.1 \cdot 10$ is 11.000000000000002 as a float, and rounded up 12. Going through whole percents and using whole numbers avoids it.

## Afterwards

<details>
<summary>Why are words lost in a mixture of experts even if the router treats all experts alike?</summary>

The number of words that come to an expert varies by chance. Some get more than their even share, and with exactly as many seats, the rest is turned away.

</details>

<details>
<summary>Why does a larger batch need fewer spare seats for each expert, in percent?</summary>

The mean load grows with the batch, but its spread only with the square root. So in percent, the loads become more alike.

</details>
