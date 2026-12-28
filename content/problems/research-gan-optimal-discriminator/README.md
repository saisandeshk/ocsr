---
name: research-gan-optimal-discriminator
title: What the best judge can see (GAN and Jensen-Shannon)
tags: [generative-models, gan, probability]
difficulty: Advanced
---

## Statement

In a [GAN](dl-generative-gan), the forger learns only from what the judge says. So it is worth asking what the best possible judge would say. If the real pictures occur with the probabilities $p(x)$ and the forged ones with $q(x)$, the judge collects

$$V = \sum_x p(x) \ln D(x) + q(x) \ln (1 - D(x))$$

and the best answer for each $x$ is $D^*(x) = \dfrac{p(x)}{p(x) + q(x)}$. With this judge, the forger plays against a distance between $p$ and $q$, the *Jensen-Shannon divergence*. With the mixture $m = (p + q) / 2$, it is

$$\text{JS}(p, q) = \frac{1}{2} \sum_x p(x) \ln \frac{p(x)}{m(x)} + \frac{1}{2} \sum_x q(x) \ln \frac{q(x)}{m(x)}, \qquad V^* = 2\,\text{JS}(p, q) - \ln 4$$

And this distance has a weakness, which you will measure. `p` and `q` have the shape $(X,)$ and sum to 1. Places may have the probability 0.

- `best_judge(p, q)` returns $D^*$, $(X,)$. Where neither real nor forged pictures occur, say $0.5$.
- `value(d, p, q)` returns $V$ as a `float`, for any judge `d`, $(X,)$ with numbers from 0 to 1. A term with the probability 0 counts as 0, whatever its logarithm is.
- `jensen_shannon(p, q)` returns the distance as a `float`, from the sums over $p$, $q$ and $m$. Here, too, a term with the probability 0 counts as 0.

### Example

First, the value of the best judge and the formula with the distance agree. Then the real pictures lie around place 50, and the forged ones 0, 3, 12, 30 or 90 places further on. From 30 on, the judge is certain, and the distance does not change any more. The forger cannot see that 30 is better than 90. The last column says how far the whole heap has to be moved.

```python
def heap(middle):
    p = np.exp(-0.5 * ((np.arange(200) - middle) / 3) ** 2)
    return p / p.sum()

p, q = heap(50), heap(53)
print(round(value(best_judge(p, q), p, q), 4),
      round(2 * jensen_shannon(p, q) - np.log(4), 4))
for off in (0, 3, 12, 30, 90):
    p, q = heap(50), heap(50 + off)
    moved = np.abs(np.cumsum(p) - np.cumsum(q)).sum()
    print(f"{off:2} JS {jensen_shannon(p, q):.4f}  moved {moved:.1f}")
```

```text output
-1.1635 -1.1635
 0 JS 0.0000  moved 0.0
 3 JS 0.1114  moved 3.0
12 JS 0.6327  moved 12.0
30 JS 0.6931  moved 30.0
90 JS 0.6931  moved 90.0
```

### Rules

- No warning appears, neither for a division by 0 nor for the logarithm of 0.
- If a judge is certain and wrong, $D = 0$ at a place with $p > 0$ or $D = 1$ with $q > 0$, the value is `-inf`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: divide only where there is something</summary>

`np.divide(a, b, out=..., where=...)` computes the places where the condition holds and leaves the others as they were in `out`. What should stand in `out` before?

</details>

<details>
<summary>Hint 2: logarithms of 0 that nobody needs</summary>

Take only the places with $p > 0$ for the first sum, and only those with $q > 0$ for the second. In `value`, what is left can still be the logarithm of 0, for a judge that is wrong. `np.errstate(divide="ignore")` keeps it quiet.

</details>

## Theory

### Why this judge is the best

Every place $x$ can be looked at by itself. There, the judge collects $p \ln D + q \ln (1 - D)$. The derivative is $p / D - q / (1 - D)$, and it is 0 for $D = p / (p + q)$. The second derivative is negative, so this is the top.

### From the value to a distance

Put $D^*$ in, with $p + q = 2m$:

$$V^* = \sum_x p \ln \frac{p}{2m} + q \ln \frac{q}{2m} = \text{KL}(p \,\|\, m) + \text{KL}(q \,\|\, m) - 2 \ln 2$$

Half of the sum of the two divergences is JS by definition. It is 0 if $p = q$, and never more than $\ln 2 = 0.693$. This largest value is reached as soon as $p$ and $q$ have no place in common.

## Explanation

Real pictures fill a tiny part of the space of all possible pixels, and so do the forged ones. Two tiny parts of a huge space hardly ever meet. So the right column of the example is the normal case, not an exception. A judge that is trained until it is perfect is certain everywhere, and the forger gets no hint in which direction to go. In practice, one trains the judge only a little in each round, uses [the other loss](dl-generative-gan) for the forger, or adds noise to all pictures so that they overlap.

The last column shows another way. How much would one have to carry, and how far, to turn one heap into the other? This is the *Wasserstein distance*. It keeps falling as the heaps come closer, so its slope always says where to go. The Wasserstein GAN is built on it. On a line it is the area between the two running sums, as in the example. For pictures it has to be estimated by a judge again, one whose scores must not change too fast.

Why not compute the distance from the value of the best judge? On paper it is the same. But take a place with $p = 0.1$ and $q = 10^{-20}$. The best judge is so sure there that $D^*$ is rounded to exactly 1, $\ln(1 - D^*)$ is $-\infty$, and so is the sum. With the mixture, the small $q$ is divided by $m$ and stays what it is. A probability close to 1 cannot say *how* close it is, and this is one more reason why networks give scores and not probabilities.

## Afterwards

<details>
<summary>What does the best possible judge of a GAN say for a picture?</summary>

The share of real ones among all pictures that look like this: p / (p + q).

</details>

<details>
<summary>What is the largest value of the Jensen-Shannon divergence, and when is it reached?</summary>

ln 2, as soon as the two distributions have nothing in common. It does not matter how far apart they are.

</details>

<details>
<summary>Why can a perfect judge be bad for the forger?</summary>

If it is certain everywhere, its answers do not change when a forgery comes a little closer to the real pictures. The forger does not learn in which direction to go.

</details>
