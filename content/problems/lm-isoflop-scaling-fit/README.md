---
name: lm-isoflop-scaling-fit
title: The bottom of a bowl
tags: [scaling-laws, regression]
difficulty: Intermediate
---

## Statement

How does one find out which size of a model is best for a given amount of computing? One tries it. For one budget, train six models of different sizes, each on as many tokens as the budget allows. The small ones are too small, the large ones have read too little, and the losses form a bowl. Its bottom is the best size, and it usually lies *between* two of the models that were tried.

Do this for four small budgets, and the four bottoms follow a law that tells you the best size for a budget that you can afford only once. Write

- `valley(N, loss)`: fit a parabola $p(x) = \alpha x^2 + \beta x + \gamma$ through the losses over $x = \ln N$ by least squares, and return the size $N$ at its lowest point. If the parabola does not open upwards, there is no bowl: raise a `ValueError`.
- `power_law(x, y)`: the pair $(a, b)$ for which $\ln y = \ln a + b \ln x$ fits best, by least squares.

### Example

Runs with four budgets. The last line asks for a budget a thousand times larger than the largest of them.

```python
def run(N, C, rng):
    D = C / (6 * N)
    return 1.69 + 406 / N**0.34 + 411 / D**0.28 + rng.normal(0, 0.01)

rng, budgets, best = np.random.default_rng(0), [1e18, 1e19, 1e20, 1e21], []
for C in budgets:
    sizes = np.geomspace(0.1, 10, 7) * 0.09 * C**0.46
    best.append(valley(sizes, np.array([run(N, C, rng) for N in sizes])))
a, b = power_law(np.array(budgets), np.array(best))
print([f"{N:.2g}" for N in best], round(b, 2))
print(f"{a * 1e24**b:.2g} weights for 1e24 operations")
```

```text output
['7.1e+07', '2e+08', '5.8e+08', '1.8e+09'] 0.47
4.3e+10 weights for 1e24 operations
```

### Rules

- The results are floats. There are at least three sizes for a valley and two points for a law, and all numbers are positive.
- The bottom may lie outside of the sizes that were tried. Return it all the same.

### Hints

<details>
<summary>Hint 1: the lowest point of a parabola</summary>

Its derivative $2\alpha x + \beta$ is 0 there. `np.polyfit(x, y, 2)` returns the three numbers, the one of $x^2$ first.

</details>

<details>
<summary>Hint 2: from the logarithm back</summary>

Both functions work with logarithms, and both have to return something without them. Which of the numbers need an `exp`?

</details>

## Theory

### Why a parabola

Near its bottom, every smooth bowl looks like a parabola: that is the beginning of its Taylor series. The fit uses all runs of a budget together, so the noise of a single one matters less. Taking the best of the seven runs would only ever return one of the sizes that were tried, and with noise often a neighbor of the right one.

Over $N$ itself, the bowl would be lopsided: steep for small models and flat for large ones. Over $\ln N$, it is nearly the same on both sides.

### From four bowls to a law

If the best size grows like $a C^b$, the bottoms lie on a straight line on logarithmic paper. The paper about Chinchilla found $b \approx 0.49$ with this method: twice the budget should go in equal parts into weights and into tokens. An earlier paper had found 0.73, because it had trained all sizes with the same schedule. That number led to models that were too large for years.

## Explanation

Both functions are `np.polyfit` on logarithms. The care goes into what one does with the result: the sign of $\alpha$, and the way back.

The errors of such a law grow with the distance. An error of 0.02 in $b$ makes 15 % over a factor of a thousand, which is less than what the choice of the learning rate can spoil. That is why this method works at all.

The runs at the edges are the expensive ones and tell little. In practice, one begins with three sizes, looks where the bottom might be, and adds runs around it.

## Afterwards

<details>
<summary>How does one find the best size of a model for a budget from a few runs?</summary>

Train several sizes with the same total number of operations and fit a parabola through their losses over the logarithm of the size. Its lowest point is the best size.

</details>

<details>
<summary>Why fit a parabola and not take the best run?</summary>

The best size lies between the ones that were tried, and each loss has noise. The parabola uses all runs together.

</details>
