---
name: arch-shuffle-sharding
title: One customer brings down five workers, and nobody notices (shuffle sharding)
tags: [architecture, reliability, probability]
difficulty: Intermediate
---

## Statement

A service has 100 workers for all customers. One customer sends a request that makes a worker crash. The client tries again, and the next worker crashes. After a minute, all 100 are down, and every customer has a failure because of a single one.

The first remedy is to divide the workers into 20 fixed groups of five. Then the bad customer takes down one group, and with it a twentieth of all customers. The second remedy costs nothing and is far better. Each customer gets *their own random selection* of five workers. Two customers now have one worker in common now and then, but hardly ever all five. And as long as one of the five works, the clients find it.

Write two functions.

- `workers_of(customer, n, k)` returns the sorted list of the `k` different workers for a customer, numbers from 0 to `n - 1`. All selections are equally likely, and the same customer always gets the same one.
- `affected(n, k, needed, bad)` returns the probability that a customer has a failure when `bad` other customers have taken down all their workers. Each of them has a random selection of `k` workers of their own. A customer has a failure if fewer than `needed` of their `k` workers are left.

### Example

```python
print(workers_of("ann", 100, 5), workers_of("bob", 100, 5))
for bad in (1, 3, 10, 20):
    groups = 1 - (1 - 5 / 100) ** bad
    print(bad, f"{groups:.3f}", f"{affected(100, 5, 1, bad):.2g}")
```

```text output
[1, 44, 46, 73, 95] [5, 42, 54, 74, 91]
1 0.050 1.3e-08
3 0.143 3.1e-05
10 0.401 0.0092
20 0.642 0.11
```

The middle column is the share of the customers that are hit with fixed groups, the right one with random selections. With one bad customer, one in 75 million is hit in place of one in 20.

### Rules

- `1 <= needed <= k <= n` and `bad >= 0`.
- `workers_of` returns the same result on each machine and after each start of the program. So `hash()` must not be used, since for texts it gives different numbers in each run.
- `affected` computes exactly and does not roll dice. The bad customers choose independently of each other, so their selections may overlap.
- `n` is at most 200, `bad` at most 50.

### Hints

<details>
<summary>Hint 1: how many of mine are dead?</summary>

If $d$ of $n$ workers are dead, and you have $k$ random ones: the number of selections with exactly $i$ dead ones is $\binom{d}{i} \binom{n - d}{k - i}$.

</details>

<details>
<summary>Hint 2: several bad customers</summary>

The number of the dead workers is random too. Compute its distribution step by step. If $d$ are dead before the next bad customer comes, how likely is it that they take down $m$ new ones? This is the same formula, applied to the workers that are still alive.

</details>

## Theory

### Why the selections are so rarely equal

There are $\binom{100}{5} = 75{,}287{,}520$ ways to choose five workers of 100. With 20 fixed groups, there are only 20. A customer is only hit if *all* of their workers are gone, and so the number of possible selections is what counts.

With more bad customers, the advantage gets smaller, but slowly. If a share $f$ of all workers is dead, then a customer has lost all five with a probability of about $f^5$. With ten bad customers, $f$ is about $1 - 0.95^{10} = 40$ percent, and $0.4^5$ is about one percent. With fixed groups, those 40 percent of all customers would be hit.

## Explanation

The method only works if the clients play along. They have to notice that a worker does not answer and try another one *of their own selection*. If they try workers at random, they carry the damage to all others.

It helps against everything that comes with a customer: a broken request, a flood of requests, a very large order. It does not help if the same faulty version of the program is on all workers, or if they all share a database that goes down. Whatever everybody has in common has to be [cut as well](risk-cut-sets), into complete copies of the system for a part of the customers. Such copies are called cells.

What does it cost? A customer can use at most $k$ workers. With a small $k$, a large customer reaches the limit sooner, with a large $k$, the selections overlap more. And with `needed = 3` of 5, for instance because the customer needs the power of three workers, two shared ones are bearable, but three are not. Then the protection is much weaker. Try it out.

The name server of Amazon works in this way. Each customer gets 4 of 2,048 virtual name servers, and that makes about 730 billion different selections.

## Afterwards

<details>
<summary>What is the difference between fixed groups and shuffle sharding?</summary>

With fixed groups, all customers of a group share all their workers and fail together. With random selections, two customers mostly share one worker or none.

</details>

<details>
<summary>What has to be true of the clients so that shuffle sharding helps?</summary>

They have to notice that a worker does not answer and change to another one of their own selection.

</details>

<details>
<summary>Against which failures does it not help?</summary>

Against everything that all workers have in common, such as a shared database, a wrong setting or a faulty version that is installed everywhere.

</details>
