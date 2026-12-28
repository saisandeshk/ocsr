---
name: research-scaling-power-law-loss
title: Ten percent better costs four times as much
tags: [scaling-laws, logarithms]
difficulty: Beginner
---

## Statement

In 2020, a study measured the loss of language models of very different sizes. Drawn on two logarithmic scales, the points lay on a straight line, over six powers of ten. A straight line there means a *power law*:

$$L(N) = \left(\frac{N_c}{N}\right)^{\alpha}$$

$N$ is the number of weights. The study found $\alpha = 0.076$ and $N_c = 8.8 \cdot 10^{13}$ for models that had read enough. The exponent is small, and that is the whole story of the following years: every small improvement asks for a much larger model.

- `loss(weights, critical=8.8e13, alpha=0.076)` returns $L$. `weights` is a number or an array of any shape.
- `weights_for(target, critical=8.8e13, alpha=0.076)` goes the other way: how many weights does a model need for this loss?
- `growth(share, alpha=0.076)` returns by which factor a model has to grow for its loss to fall to the given share of what it was. For ten percent less, `share` is 0.9.

### Example

```python
for n in (1e6, 1e8, 1e10, 1e12):
    print(f"{n:.0e} weights: loss {loss(n):.2f}")
print(f"{weights_for(2.0):.2e} weights for a loss of 2")
for share in (0.9, 0.8, 0.5):
    print(f"{share:.0%} of the loss: {growth(share):,.0f} times as many weights")
```

```text output
1e+06 weights: loss 4.02
1e+08 weights: loss 2.83
1e+10 weights: loss 1.99
1e+12 weights: loss 1.41
9.63e+09 weights for a loss of 2
90% of the loss: 4 times as many weights
80% of the loss: 19 times as many weights
50% of the loss: 9,139 times as many weights
```

### Rules

- `weights`, `target` and `share` are above 0. For a number, the result is a `float`.
- `growth` does not know $N_c$, and does not need it.

### Hints

<details>
<summary>Hint 1: turning a power around</summary>

If $L = x^\alpha$, then $x = L^{1/\alpha}$. What is $x$ here, and how do you get $N$ out of it?

</details>

<details>
<summary>Hint 2: a ratio of two losses</summary>

Write $L(N_2) / L(N_1)$. What is left of $N_c$?

</details>

## Theory

### What a power law says

In a power law, a *factor* in the size always brings the same factor in the loss, wherever one starts. Ten times as many weights bring the loss to $10^{-0.076} = 84\,\%$, from a million to ten million as well as from ten billion to a hundred billion. For the other direction,

$$\frac{N_2}{N_1} = \left(\frac{L_1}{L_2}\right)^{1/\alpha}$$

and $\frac{1}{0.076} = 13.2$ is a large exponent. That is why the numbers in the last lines of the example grow so quickly.

On logarithmic scales, $\ln L = -\alpha \ln N + \alpha \ln N_c$: a line with the slope $-\alpha$.

### Is ten percent worth it?

A loss of 2.0 against 2.2 does not look like much. But it is the mean over all tokens. For the right token, it means a probability of 13.5 % in place of 11.1 % on average, at every place of the text. And some abilities, such as adding numbers, are of no use until nearly every token is right.

## Explanation

The law has no bottom: with enough weights, the loss would go to 0. That cannot be. Some of what people write cannot be guessed by anyone. Later studies added a constant for that, and a second part for the [amount of text](research-chinchilla-optimal-tokens). They came to other exponents too. In the first study, large models had read too little, and that made size look better than it is.

A straight line on two logarithmic scales is soon found, because such scales make everything look straight. One should look at how far the points are from the line, and be careful with going on beyond the last one.

The law holds for the *loss*. How well a model answers questions follows from it only in a loose way.

## Afterwards

<details>
<summary>What does a power law look like on two logarithmic scales, and what does its slope mean?</summary>

A straight line. The slope is the exponent: by which power the loss changes with the size.

</details>

<details>
<summary>A model with α = 0.076 should get ten percent less loss from its size alone. How much larger must it be?</summary>

About four times: 0.9 to the power of -1/0.076.

</details>
