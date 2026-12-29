---
name: nerf-importance-sampling
title: Look closer where something is (importance sampling along a ray)
tags: [rendering, sampling, nerf]
difficulty: Advanced
---

## Statement

A [picture of a density](nerf-volume-rendering) asks a neural network at many places on every ray, and nearly all of these places are empty air. A surface is thin. With pieces of equal length, one or two of them meet it, and hundreds are wasted.

So one goes twice. The first pass has few pieces and gives rough weights: how much of the light ends in which piece. The second pass puts its new places where the weight is.

Read the weights as a distribution: a piece with a tenth of all weight should get a tenth of the new places, spread evenly inside of it. To get there, let the running sum of the weights go from 0 at the first edge to 1 at the last one, along a straight line inside each piece. For a number $u$ between 0 and 1, the place is where this line reaches $u$. Here are three pieces with the weights 0.1, 0.8 and 0.1:

```text
running sum   0   0.1             0.5             0.9   1
              ├───┼───────────────┬───────────────┼───┤
                                  │ u = 0.5
                                  ▼
place         ├────────────┼──────┴─────┼─────────────┤
              2            3     3.5    4             5
```

Write two functions, for $R$ rays at once.

- `locate(edges, weights, u)`: `edges` is `(R, S + 1)`, `weights` is `(R, S)`, and `u` is `(R, K)`, with $0 \le u < 1$. Return the places, `(R, K)`, in the order of `u`. The piece for $u$ is the first one at whose end the running sum is *greater* than $u$.
- `refine(edges, weights, count, rng)`: draws `count` new places for each ray and returns them together with the old edges, sorted, as `(R, S + 1 + count)`. So that the new places do not crowd by chance, the range of $u$ is cut into `count` equal parts, and each part gives one: $u_k = (k + r_k) / \text{count}$, where the $r_k$ are `rng.random((R, count))`.

### Example

First by hand: the running sums are 0.1, 0.9 and 1. Then a surface of 5 cm at a distance of 5 m. How many edges lie in it, with 128 equal pieces, and with 64 that are refined by 64?

```python
edges = np.array([[2.0, 3, 4, 5]])
weights = np.array([[0.1, 0.8, 0.1]])
print(locate(edges, weights, np.array([[0.05, 0.1, 0.5, 0.7]])))

coarse = np.linspace(2, 6, 65)[None]
middle = (coarse[:, 1:] + coarse[:, :-1]) / 2
found = 1.0 * ((middle > 5) & (middle < 5.05))
fine = refine(coarse, found, 64, np.random.default_rng(0))
for places in (np.linspace(2, 6, 129), fine[0]):
    print(len(places), ((places > 5) & (places < 5.05)).sum())
```

```text output
[[2.5  3.   3.5  3.75]]
129 1
129 51
```

Both ask at 129 places. The equal pieces have one of them inside the surface, and the refined ones 51.

### Rules

- The weights of a ray need not add up to 1. Divide by their sum.
- If all weights of a ray are 0, treat all of its pieces as if they had the same weight.
- A piece with the weight 0 gets no place inside. A place may lie on its edge.
- The places come from one call `rng.random((R, count))`, and nothing else is drawn.
- No loop over the rays. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which piece?</summary>

Compare all running sums of a ray with one $u$: you get `False, False, True, True`. `argmax` gives the place of the first `True`. For $K$ numbers on $R$ rays, the comparison has the shape `(R, K, S)`.

</details>

<details>
<summary>Hint 2: where in the piece?</summary>

You know the running sum at both ends of the piece, and $u$ lies between them. Which part of the way from one to the other has it gone? The place has gone the same part from edge to edge.

</details>

<details>
<summary>Hint 3: a different piece for every number</summary>

With `piece` of the shape `(R, K)`, `edges[ray, piece]` takes the right row for each one if `ray` is `np.arange(R)[:, None]`.

</details>

## Theory

### Why this gives the right distribution

Let $F(x)$ be the running sum at the place $x$, and $u$ a random number that is equally likely everywhere between 0 and 1. The place is $x = F^{-1}(u)$. How likely is it that $x$ lies before some $a$? That is the case exactly if $u < F(a)$, and the probability of this is $F(a)$. So the places have $F$ as their distribution, whatever $F$ looks like. In a piece with a tenth of the weight, $F$ rises by 0.1, and a tenth of the $u$ falls into it.

### Why the range of u is cut into parts

Ten free random numbers often leave a gap and crowd elsewhere. If the $k$-th one has to lie in the $k$-th tenth, every tenth of the weight gets exactly one place. The mean result is the same, and the noise is smaller.

## Explanation

The strict comparison matters at the borders. For $u = 0$ and a first piece without weight, the running sum 0 is not greater than 0, so the piece is passed over. That also protects the division: a chosen piece always ends higher than it begins.

Dividing by the last running sum, and not by a sum computed in another way, makes the last value exactly 1. So for every $u$ below 1 there is a piece. If it were 0.9999999, `argmax` would find no `True` and answer 0, and once in a while a place would jump to the start of the ray.

The NeRF paper uses 64 places in the first pass and 128 in the second, with a network of its own for each. Its program adds a small number to all weights. That avoids a division by 0, and it keeps every piece open: a rough pass can miss something thin, and what gets no place is never found. Later work, Mip-NeRF 360, trains a small network that gives only the weights for the first passes, and asks the large one only at the end.

The same trick stands behind [drawing a word](txf-lm-temperature-topk-sampling): a running sum, and a look at where $u$ falls.

## Afterwards

<details>
<summary>How do you turn an evenly distributed random number into one with any distribution you like?</summary>

Take the running sum of the distribution, from 0 to 1, and find the place at which it reaches the number. A stretch over which the sum rises by 0.1 is hit by a tenth of the numbers.

</details>

<details>
<summary>Why does a renderer look twice along each ray?</summary>

Most of a ray is empty. The first look finds roughly where something is, and the second one spends its places there. The same number of questions to the network gives far more detail.

</details>

<details>
<summary>What can go wrong if places are drawn only where the first pass found weight?</summary>

A thin thing that the first pass has missed gets no places, and is never found. A small amount added to all weights keeps every piece open.

</details>
