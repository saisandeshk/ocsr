---
name: dl-training-weight-initialization
title: How large weights should start
tags: [deep-learning, layers, initialization]
difficulty: Intermediate
---

## Statement

Random weights that are a little too small make the numbers shrink in every layer, and after thirty layers nothing is left. A little too large, and they explode. The right size depends on two lengths: `fan_in`, the number of inputs of a unit, and `fan_out`, the number of units that each input goes to. All weights are drawn with mean 0, so what you choose is their variance:

| | variance of a weight | for |
| --- | --- | --- |
| Xavier | $\dfrac{2}{\text{fan\_in} + \text{fan\_out}}$ | tanh |
| Kaiming | $\dfrac{\text{gain}^2}{\text{fan\_in}}$ | ReLU, with gain $\sqrt{2}$ |

A random generator does not take a variance. It wants the standard deviation of a normal distribution, or the limits of a uniform one. Write four functions that return this one number:

- `xavier_normal_std(fan_in, fan_out)` and `kaiming_normal_std(fan_in, gain)` return the standard deviation.
- `xavier_uniform_bound(fan_in, fan_out)` and `kaiming_uniform_bound(fan_in, gain)` return $a$, so that a uniform draw between $-a$ and $a$ has the variance of the table.

### Example

What is left of the numbers after thirty layers with ReLU. Kaiming keeps their size. Xavier is meant for another activation, and loses nearly everything.

```python
def after_30_layers(std):
    rng = np.random.default_rng(0)
    x = rng.normal(size=(100, 256))
    for _ in range(30):
        x = np.maximum(x @ rng.normal(0, std, (256, 256)), 0)
    return np.sqrt((x**2).mean())

print(f"{after_30_layers(kaiming_normal_std(256)):.2g}")
print(f"{after_30_layers(xavier_normal_std(256, 256)):.2g}")
```

```text output
1.3
4e-05
```

### Rules

- `gain` is $\sqrt{2}$ unless it is given.
- All four return a number, not an array.
- Nothing is drawn here.

### Hints

<details>
<summary>Hint 1: the normal ones</summary>

How do you get from a variance to a standard deviation? For Kaiming the gain can then stand outside the root.

</details>

<details>
<summary>Hint 2: the variance of a uniform draw</summary>

With mean 0 the variance is the mean of $x^2$. For a uniform draw between $-a$ and $a$, that is $\frac{1}{2a} \int_{-a}^{a} x^2\, dx$. What do you get?

</details>

<details>
<summary>Hint 3: from the variance to the limit</summary>

Set the result equal to the variance of the table and solve for $a$. The limit is the standard deviation times a constant that is the same for Xavier and Kaiming, so you can build on the first two functions.

</details>

## Theory

### Forward asks for one thing, backward for another

A unit computes $y = \sum_i w_i x_i$ with `fan_in` terms. With independent weights of mean 0, the mean square is

$$\mathbb{E}[y^2] = \text{fan\_in} \cdot \operatorname{Var}(w) \cdot \mathbb{E}[x^2]$$

It stays the same if $\operatorname{Var}(w) = 1 / \text{fan\_in}$. On the way back, every input collects gradients from `fan_out` units. By the same argument the gradients keep their size if $\operatorname{Var}(w) = 1 / \text{fan\_out}$. Both hold only for a square layer. Xavier takes the variance that belongs to the mean of the two lengths.

### Where the 2 of Kaiming comes from

ReLU sets the negative half of the numbers to 0. The inputs of the next layer have lost half of their mean square, so the weights need twice the variance: $2 / \text{fan\_in}$. Without the 2, each layer halves the mean square. After thirty layers the numbers themselves are smaller by $2^{15}$, about 33,000, and that is the second line of the example.

## Explanation

The two functions for the uniform draw multiply the standard deviation by $\sqrt{3}$, because the variance of a uniform draw is $a^2 / 3$. Whether you draw from a normal or a uniform distribution hardly matters. The variance does.

The gain is squared in the variance and stands as it is in the standard deviation. Squaring it a second time goes unnoticed for a gain of 1.

In PyTorch these are `torch.nn.init.xavier_uniform_` and its relatives. A plain `torch.nn.Linear` starts with neither: its limit is $1 / \sqrt{\text{fan\_in}}$, a variance of $1 / (3\, \text{fan\_in})$. A deep network with ReLU and without normalization layers therefore needs an initialization that you call yourself.

## Afterwards

<details>
<summary>Which variance do the weights need so that a layer behind a ReLU keeps the size of its numbers?</summary>

$2 / \text{fan\_in}$. The sum has `fan_in` terms, and ReLU has removed half of the mean square.

</details>

<details>
<summary>What is the variance of a uniform draw between $-a$ and $a$?</summary>

$a^2 / 3$. So the limit is $\sqrt{3}$ times the standard deviation you want.

</details>

<details>
<summary>Why does Xavier use both `fan_in` and `fan_out`?</summary>

The numbers of the forward pass keep their size with $1 / \text{fan\_in}$, the gradients with $1 / \text{fan\_out}$. Xavier is the compromise between them.

</details>
