---
name: dl-training-adamax
title: One bad batch, and thousands of short steps (Adamax)
tags: [optimization, adaptive-methods, training]
difficulty: Intermediate
---

## Statement

[Adam](dl-training-adam-full-update) divides by the root of a mean of squares. Its authors gave it a brother in the same paper that divides by something simpler: the *largest* gradient of late. In each step the old maximum shrinks a little, and a new gradient replaces it if it is larger:

$$m \leftarrow \beta_1 m + (1 - \beta_1)\, g, \qquad u \leftarrow \max(\beta_2 u,\; |g|)$$

$$w \leftarrow w - \frac{\text{lr}}{1 - \beta_1^t} \cdot \frac{m}{u + \epsilon}$$

Only $m$ needs a correction for its start from 0. A maximum has no such start.

Write `adamax_step(w, g, m, u, t, lr=0.002, beta1=0.9, beta2=0.999, eps=1e-8)`. The four arrays have the same shape, and $t$ is 1 for the first step. It returns the triple of the new `w`, `m` and `u`.

### Example

The gradient of a weight is 1 in every step. Only in step 1000 a broken batch gives 100. How long are the steps afterwards, compared with the learning rate?

```python
def adam(m, v, t):
    return m / (1 - 0.9**t) / np.sqrt(v / (1 - 0.999**t))

w, m, u, v = np.zeros(1), np.zeros(1), np.zeros(1), 0.0
print(" after  Adamax   Adam")
for t in range(1, 5701):
    g = np.array([100.0 if t == 1000 else 1.0])
    new, m, u = adamax_step(w, g, m, u, t, lr=1.0)
    v = 0.999 * v + 0.001 * g[0]**2
    if t - 1000 in (-1, 100, 1000, 4000, 4700):
        print(f"{t - 1000:6} {(w - new)[0]:7.3f} {adam(m, v, t)[0]:6.3f}")
    w = new
```

```text output
 after  Adamax   Adam
    -1   1.000  1.000
   100   0.011  0.262
  1000   0.027  0.436
  4000   0.547  0.919
  4700   1.000  0.957
```

A single number was wrong, and a thousand steps later this weight still moves at three percent of its speed.

### Rules

- $u$ is compared number by number, not for the whole array.
- `m` and `u` are returned as they are, without the correction.
- Where a weight has never had a gradient, it stays in its place, without a warning.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which maximum?</summary>

`np.max` finds one number in an array. You need the larger one of two arrays at every place.

</details>

<details>
<summary>Hint 2: the first step</summary>

With $t = 1$ and both states at 0, what are $m / (1 - \beta_1)$ and $u$? How long is the step then?

</details>

## Theory

### From squares to the maximum

Adam uses the second power, and one can use any other. With a large $p$:

$$v_t = \beta_2^p\, v_{t-1} + (1 - \beta_2^p)\, |g_t|^p, \qquad u_t = v_t^{1/p}$$

Written out, $u_t$ is the $p$-th root of a sum of $\left(\beta_2^{t-i} |g_i|\right)^p$ over all steps $i$, with a factor that goes to 1. The larger $p$ gets, the more the largest term outweighs all others. In the limit only this one is left:

$$u_t = \max_i\; \beta_2^{\,t-i}\, |g_i|$$

This is what the short formula with $\max$ computes from step to step.

### How long an outlier stays

A gradient that is $c$ times as large as the others rules until $\beta_2^n c < 1$, that is, for $n = \ln c / (-\ln \beta_2)$ steps. For $c = 100$ and $\beta_2 = 0.999$, these are 4,603 steps. In Adam, the same outlier enters a mean, with the weight 0.001. The root of $1 + 0.001 \cdot 100^2$ is 3.3, not 100.

The good side of the maximum: no step gets longer than the learning rate, up to one percent. For $m$ is a mean of gradients, and $u$ is at least as large as each of them, apart from the slow shrinking.

## Explanation

`np.maximum(beta2 * u, np.abs(g))` holds the whole idea. The mistake that one does not see: leave out the correction of $m$, and the first step is ten times too short, the tenth one still by a third. Nothing breaks, and the start is slow.

Where to put $\epsilon$ is a matter of taste. The paper has none at all, and PyTorch adds it to $|g|$ inside the maximum.

Adamax has its place where most gradients of a weight are 0, as in the rows of an embedding. Let a weight have a gradient in only every hundredth step. Then the mean of its squares is a hundredth of the square, and the root a tenth of the gradient. In Adam, each of these gradients moves the weight by about ten learning rates in all. Divided by the maximum, it is one.

In a training with outliers, combine it with [clipping](dl-training-gradient-clipping), or take Adam.

## Afterwards

<details>
<summary>By what does Adamax divide, in place of Adam's root of a mean of squares?</summary>

By the largest gradient of the past, where older ones have shrunk by $\beta_2$ in each step.

</details>

<details>
<summary>Why does the maximum need no correction for its start from 0?</summary>

After the first step it is the size of the first gradient, and nothing of the 0 is left in it. A mean still has most of its weight on the 0.

</details>

<details>
<summary>What does one very large gradient do to the next steps of Adamax?</summary>

It makes them short for a long time, until the maximum has shrunk to the usual size. For a hundredfold gradient and $\beta_2 = 0.999$, this takes about 4,600 steps.

</details>
