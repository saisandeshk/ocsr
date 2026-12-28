---
name: systems-perf-iterative-pruning-schedule
title: Throw some away, learn again, and repeat (gradual pruning)
tags: [performance, compression]
difficulty: Advanced
---

## Statement

[Pruning](systems-perf-magnitude-pruning) removes the weights that are closest to 0. If one removes nine tenths of them at once, much is lost that the small weights had held together. It goes better in rounds: remove some, train the network for a while so that the others can take over, then remove some more.

Most weights go in the first rounds, when there is plenty that nobody misses, and only a few in the last ones, when every weight counts. After round $t$ of $T$, the share of the weights that are 0 is

$$s_t = s\left(1 - \left(1 - \frac tT\right)^3\right)$$

with the final share $s$. Write two functions.

- `cubic_sparsity(step, steps, target)` returns $s_t$ for the rounds $1$ to $T$.
- `prune_gradually(X, y, target, steps)` does it for a linear model, where learning takes a moment. Begin with the best weights for all inputs. In each round, let `magnitude_prune` bring the weights of the last round to the share of this one, and then learn again with the weights that are not 0. Return the weights after the last round, $(D,)$.

`fit(X, y, keep)` is given. It finds the best weights, of which only those in `keep` may differ from 0.

### Example

Six sensors measure nearly the same thing, which counts 3 in the answer. Two more measure other things, which count 2 and 1.9. Only two of the eight may stay. The six share their 3, so each has only about 0.5. In a single round all six are thrown out, and with them what matters most.

```python
rng = np.random.default_rng(0)
a, b, c = rng.normal(size=(3, 200))
sensors = [a + 0.1 * rng.normal(size=200) for _ in range(6)]
X, y = np.column_stack([*sensors, b, c]), 3 * a + 2 * b + 1.9 * c
print(fit(X, y, np.ones(8, dtype=bool)).round(1))
for steps in (1, 4):
    w = prune_gradually(X, y, target=0.75, steps=steps)
    print(w.round(1), round(np.mean((X @ w - y) ** 2), 1))
print([round(cubic_sparsity(t, 4, 0.75), 3) for t in (1, 2, 3, 4)])
```

```text output
[0.4 0.7 0.5 0.4 0.5 0.4 2.  1.9]
[0.  0.  0.  0.  0.  0.  1.8 2.1] 8.2
[0.  3.1 0.  0.  0.  0.  2.1 0. ] 3.6
[0.434, 0.656, 0.738, 0.75]
```

### Rules

- `magnitude_prune` rounds the number of weights down, and a weight that has gone stays away.
- After the last round, too, the weights learn again.
- `steps` is at least 1, and `target` lies between 0 and 1, but below 1.

### Hints

<details>
<summary>Hint 1: which weights may come back?</summary>

None. After pruning, `pruned != 0` says which weights may go on learning. The others are 0 in the next round as well, and so they are the smallest ones.

</details>

<details>
<summary>Hint 2: the order in a round</summary>

First the share for this round, then the pruning, then the learning. What has to be there before the first round?

</details>

## Theory

### Why the six sensors lose together

The size of a weight says how much *it* does, while all others are there. If several inputs say the same, they share the work, and each one alone looks unimportant. Take away one of them and learn again, and the other five take over its share: 0.5 becomes 0.6, then 0.75, then 1, then 1.5, and at last one of them carries all 3. Now it is the largest weight of all, and stays. The size of the weights tells the truth only if one asks again after each step.

In a network, neurons that do nearly the same are the rule, and not the exception.

### Why the third power?

The curve begins steeply and ends flat. In the first quarter of the rounds, more than half of all the weights go that will ever go. In the last quarter it is less than 2 in 100. So the network has the most time to recover when it needs it most.

## Explanation

The rounds need no memory of what has gone: a weight that is 0 is among the smallest in the next round, so it is counted again. That is why the shares are those of *all* weights, and not of those that are left.

For a real network, `fit` is a few hundred or thousand steps of training, with the zeros held at 0 by a mask. The weights are not pruned after every step, but every hundred steps or so. PyTorch has the masks in `torch.nn.utils.prune`. One can go further and ask which weights the network should have begun with, to learn with only those from the start: that is the question of the *lottery ticket hypothesis*.

## Afterwards

<details>
<summary>Why does pruning in several rounds with training in between work better than all at once?</summary>

Weights that share a task each look small. After some have gone and the rest has learned again, the others have taken over their part, and their size shows what they are worth.

</details>

<details>
<summary>Why do most weights go in the first rounds, and few in the last ones?</summary>

In the beginning there are many that nobody misses. At the end each one counts, and the network needs time to recover from each loss.

</details>
