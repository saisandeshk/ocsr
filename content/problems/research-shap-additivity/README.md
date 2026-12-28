---
name: research-shap-additivity
title: Fair shares from a few hundred orders
tags: [explanation, simulation]
difficulty: Intermediate
---

## Statement

[Exact Shapley values](research-shap-exact-shapley) need $2^n$ calls of the model. For 30 features, that is a billion. But a mean over all orders can be estimated like any other mean: from a sample. Draw an order at random, walk along it, and note the step that each feature makes. Do it a few hundred times, and take the mean.

The features that are not switched on yet need a value. Instead of one fixed baseline, take a row at random from a *background*, a table of typical rows. Write `sampled_shares(f, x, background, runs, rng)`:

- `f` maps a table of rows $(K, n)$ to $K$ numbers. `x` has the shape $(n,)$ and `background` $(B, n)$.
- Repeat `runs` times: draw a row, `background[rng.integers(B)]`. Draw an order, `rng.permutation(n)`. Begin with the row, and set its features to those of `x` in this order, one after the other. The change of `f` at each step belongs to the feature that was set.
- Return the pair `(shares, base)`: the mean change for each feature, shape $(n,)$, and the mean of `f` over the drawn rows, a float.

### Example

```python
f = lambda Z: Z[:, 0] + 2 * Z[:, 1] + 4 * Z[:, 0] * Z[:, 1]
x, zeros = np.ones(3), np.zeros((1, 3))
for runs in (3, 1000):
    shares, base = sampled_shares(f, x, zeros, runs, np.random.default_rng(0))
    print(shares.round(2), base, round(base + shares.sum(), 6), f(x[None])[0])
```

```text output
[2.33 4.67 0.  ] 0.0 7.0 7.0
[3.08 3.92 0.  ] 0.0 7.0 7.0
```

With three orders, the shares are rough. But they add up to the prediction exactly, even then.

### Rules

- Call `f` once per run, with a table of all $n + 1$ stages of the walk: the row itself first, and `x` last.
- In each run, draw the row first and then the order, with exactly these two calls of `rng`.
- `x` and `background` are not changed.

### Hints

<details>
<summary>Hint 1: the stages of a walk as a table</summary>

In stage $k$, the first $k$ features of the order have the value of `x`. For each feature, the only question is from which stage on it is switched on. That is its place in the order.

</details>

<details>
<summary>Hint 2: from stages to changes</summary>

`np.diff` of the $n + 1$ outputs gives $n$ changes, in the order of the walk. The change at step $k$ belongs to the feature `order[k]`.

</details>

## Theory

### Why it adds up exactly

Along one walk, the changes telescope: every value in the middle is added once and subtracted once. What is left is $f(x) - f(\text{row})$. That holds for each walk, so it holds for the mean:

$$\text{base} + \sum_i \phi_i = f(x)$$

It holds for 3 walks as for a million. So the fact that the shares add up is no sign that there were enough walks. It only shows that there is no mistake in the bookkeeping.

### How many walks?

The changes of one feature scatter with some standard deviation $\sigma_i$, and the mean of $R$ walks with $\sigma_i / \sqrt R$. Four times as many walks halve the error, whatever the number of features is. That is what makes the sample useful where the exact sum is out of reach.

A feature whose step is always the same, as in a purely additive model, has $\sigma_i = 0$ and is exact after one walk. Only the parts in which features act together need many.

## Explanation

The table of the stages comes from one comparison: `rank[i] < k` says whether feature $i$ is switched on in stage $k$, where `rank` is the place of each feature in the order. `np.argsort(order)` gives this place.

One call of `f` with a table is much faster than $n + 1$ calls with single rows. For a network on a GPU, one would put the tables of many runs together.

Report the scatter as well. A list of shares without it invites one to explain noise.

Mixing `x` with a random row can create rows that do not exist, such as a flat of 20 square meters with five rooms. The model was never trained on those. This is the main weakness of the method, and more walks do not help.

## Afterwards

<details>
<summary>The sampled shares add up exactly to the prediction. Does this mean that there were enough samples?</summary>

No. Each single walk adds up exactly, whatever it is. One sees the accuracy only from the scatter between walks.

</details>

<details>
<summary>How do you estimate a mean over all orders of 30 features?</summary>

From random orders. The error falls with the root of their number and does not depend on how many orders there are.

</details>
