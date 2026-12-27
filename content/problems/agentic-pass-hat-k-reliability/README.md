---
name: agentic-pass-hat-k-reliability
title: "It works once. Does it work every time?"
tags: [agents, evaluation, statistics]
difficulty: Intermediate
---

## Statement

An agent that solves a task in 9 of 10 runs sounds good. A shop that lets it handle eight customers will see at least one failure in more than half of the cases. For an agent that acts, the question is not whether it can do something but whether it does it every time. $\text{pass}^k$ is the probability that `k` runs of the same task all succeed. Its counterpart $\text{pass@}k$ is the probability that at least one of `k` succeeds, which is what counts if you can try again and check the result.

You have `n` runs of a task, `c` of them with success. Take `k` of these runs at random, without putting any back. How often are all of them successes, and how often is there at least one?

- `pass_hat_k(n, c, k)` estimates $\text{pass}^k$.
- `pass_at_k(n, c, k)` estimates $\text{pass@}k$.
- `mean_pass_hat_k(ns, cs, k)` takes the numbers for many tasks and returns the mean of $\text{pass}^k$ over the tasks.

All three return a `float`.

### Example

One agent, with 6 successes in 10 runs. The more runs have to succeed, the worse it looks. The more tries it gets, the better. The last line has two tasks, one that always works and one that never does.

```python
for k in (1, 2, 3, 4):
    print(k, round(pass_hat_k(10, 6, k), 3), round(pass_at_k(10, 6, k), 3))
print(mean_pass_hat_k([4, 4], [4, 0], k=2))
```

```text output
1 0.6 0.6
2 0.333 0.867
3 0.167 0.967
4 0.071 0.995
0.5
```

### Rules

- `k` runs can only be drawn if there are that many. For `k > n`, both estimates raise a `ValueError`.
- Every task counts the same in the mean, whatever its number of runs.

### Hints

<details>
<summary>Hint 1: count the ways</summary>

In how many ways can you choose `k` of the `n` runs? In how many of them are all chosen runs successes? Python has `math.comb` for this.

</details>

<details>
<summary>Hint 2: at least one</summary>

"At least one success" is awkward to count. What is the opposite, and how many ways does it have?

</details>

## Theory

### Why not the power of the rate?

If the true success rate is $p$, then $\text{pass}^k = p^k$. It is tempting to put in the measured rate and compute $(c/n)^k$. That is too optimistic. Take $p = 1/2$ and two runs, with $k = 2$. The truth is $1/4$. The measured rate is 1 in a quarter of all cases, $1/2$ in half of them and 0 in the rest, so on average the power gives

$$\tfrac{1}{4} \cdot 1 + \tfrac{1}{2} \cdot \tfrac{1}{4} + \tfrac{1}{4} \cdot 0 = \tfrac{3}{8}$$

Drawing without putting back gives 1 only if both runs succeeded, which happens in a quarter of the cases, on average exactly $1/4$. In general, any `k` of the runs are `k` independent tries, and all succeed with probability $p^k$. The average over all choices of `k` runs has the same expectation.

## Explanation

$$\text{pass}^k \approx \binom{c}{k} \Big/ \binom{n}{k} \qquad \text{pass@}k \approx 1 - \binom{n-c}{k} \Big/ \binom{n}{k}$$

`math.comb(c, k)` is 0 for `c < k`, so the case of too few successes needs no line of its own. Only `k > n` does, or it would end in a division by zero that explains nothing.

The mean must be taken over tasks, at the end. If you throw the runs of all tasks together, an agent that always solves one half of the tasks and never the other looks like one that flips a coin on each of them. For users these are two different agents.

The two numbers pull apart: with 4 tries of an agent with a rate of 0.7, at least one succeeds in 99% of the cases, and all succeed in 24%. Which one matters depends on whether somebody checks the result. For code with tests it is pass@k, and the benchmark HumanEval made it known. For an agent that books flights it is pass^k, which came with the benchmark τ-bench.

## Afterwards

<details>
<summary>What is the difference between pass@k and pass^k?</summary>

pass@k: at least one of k runs succeeds. pass^k: all of them do. With growing k, the first one rises and the second one falls.

</details>

<details>
<summary>Why is (c/n)^k not a good estimate of pass^k?</summary>

It is too high on average. The fair one draws k of the n runs without putting back: comb(c, k) / comb(n, k).

</details>
