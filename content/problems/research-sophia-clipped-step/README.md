---
name: research-sophia-clipped-step
title: Divide by the curvature, but never trust it far (Sophia)
tags: [optimization, second-order, training]
difficulty: Advanced
---

## Statement

A valley is steep across and flat along. A step that is right for the steep side gets nowhere on the flat one. Newton's answer: divide each slope by the curvature in its direction. Two things speak against it. The curvature of a network costs too much to compute, and where it is close to 0 or negative, the quotient sends you far away or uphill. *Sophia* answers both: it guesses the curvature by a throw of coins, and cuts off every step that gets too long.

**The curvature.** `curvatures(times, n, rng, draws)` estimates the diagonal of the [matrix of second derivatives](math-hessian) $H$. `times(u)` returns the product $Hu$ for a vector $u$ of the length $n$. For each draw, throw a coin for every entry of $u$, $+1$ or $-1$, and compute $u \odot Hu$. Return the mean over all draws, $(n,)$.

**The step.** `sophia_step(w, m, h, lr, gamma, eps=1e-12)` returns the new weights. `w`, the mean gradient `m` and the curvature `h` are all $(n,)$:

$$w \leftarrow w - \text{lr} \cdot \text{clip}\!\left( \frac{m}{\max(\gamma h,\, \epsilon)},\; -1,\; 1 \right)$$

### Example

The valley from the paper: 69 times as steep across as along, with the minimum at $(1, 4)$. Plain descent uses the largest rate that the steep side allows. After how many steps are both within 0.01 of the minimum?

```python
def grad(w):
    x, y = w
    bowl, slope = 1.3 * x**2 + 2 * x + 1, 2.6 * x + 2
    return np.array([16 * (x - 1) * bowl + 8 * (x - 1)**2 * slope, y - 4])

def times(w):
    return lambda u: (grad(w + 1e-5 * u) - grad(w - 1e-5 * u)) / 2e-5

def plain(w):
    return w - 0.028 * grad(w)

def sophia(w):
    h = curvatures(times(w), 2, np.random.default_rng(0), draws=1)
    return sophia_step(w, grad(w), h, lr=0.2, gamma=0.2)

for step in (plain, sophia):
    w, count = np.array([0.1, 0.0]), 0
    while np.abs(w - [1, 4]).max() > 0.01:
        w, count = step(w), count + 1
    print(step.__name__, count)
print(curvatures(times(np.array([0.1, 0.0])), 2, np.random.default_rng(0), 1))
```

```text output
plain 211
sophia 20
[-28.832   1.   ]
```

The last line is the curvature at the start. Across the valley it is negative there, and Newton's step would go away from the minimum.

### Rules

- Each draw is one call `rng.choice([-1.0, 1.0], size=n)`, and one call of `times`.
- The bound $\epsilon$ is applied to $\gamma h$, before dividing.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a negative curvature</summary>

What is $\max(\gamma h, \epsilon)$ if $h$ is negative? How large is the quotient then, and what does the clip make of it? Which sign has the step?

</details>

<details>
<summary>Hint 2: three functions of NumPy</summary>

The step is one line with `np.maximum` and `np.clip`. `np.max` is something else: it gives a single number for the whole array.

</details>

## Theory

### Why coins find the diagonal

Entry $i$ of $u \odot Hu$ is

$$u_i \sum_j H_{ij} u_j = H_{ii} u_i^2 + \sum_{j \ne i} H_{ij}\, u_i u_j$$

$u_i^2$ is always 1. The product $u_i u_j$ of two coins is $+1$ or $-1$ equally often, so the second part is 0 on average. What is left is $H_{ii}$. A single draw is off by about the root of $\sum_{j \ne i} H_{ij}^2$, and the mean over $K$ draws by $\sqrt K$ times less. If $H$ is diagonal, as in the example, one draw is exact. The method is called *Hutchinson's estimator*.

### Two regimes in one formula

If $\gamma h$ is large compared with the slope, nothing is clipped, and the step is $\frac{\text{lr}}{\gamma} \cdot \frac{m}{h}$. With $\text{lr} = \gamma$ this is Newton's step.

Otherwise the step is $\text{lr}$ in the direction of $-m$, whatever the curvature says. No weight ever moves by more than $\text{lr}$. So a bad guess of $h$ costs little, and in a place with negative curvature the step still goes downhill.

## Explanation

The clip is what makes the cheap guess usable. Newton's method with a single draw would now and then divide by a number that is far too small.

In a real training, `m` is a running mean of the gradients as in [Adam](dl-training-adam-full-update). `h` is a running mean too, and it is measured only in every tenth step. A product with $H$ costs about as much as two gradients, so this adds a fifth to the work, and less if only a part of the batch is used for it. The paper reports that language models need half as many steps as with AdamW.

Compare the denominators. Adam divides by the root of the mean *squared* gradient. This is a measure of how large the gradients are, not of how fast they change. On the flat side of a valley, both are small, so Adam gets along there too.

The paper also has a variant that takes the squares of gradients with drawn labels for the curvature. It is never negative, and needs no product with $H$.

## Afterwards

<details>
<summary>How does one estimate the diagonal of a matrix from products with vectors alone?</summary>

Draw a vector $u$ of $+1$ and $-1$ and multiply $u$ with $Hu$ entry by entry. On average, this is the diagonal, because the products of different coins cancel.

</details>

<details>
<summary>What does Sophia do where the curvature is negative or close to 0?</summary>

The quotient becomes huge and is clipped. The weight moves by the learning rate, downhill.

</details>

<details>
<summary>Why divide the gradient by the curvature at all?</summary>

In a flat direction the minimum is far away compared with the slope, and in a steep one it is close. The quotient is the distance to the minimum of a parabola.

</details>
