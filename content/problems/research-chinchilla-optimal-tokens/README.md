---
name: research-chinchilla-optimal-tokens
title: A larger model, or more to read?
tags: [scaling-laws, optimization]
difficulty: Intermediate
---

## Statement

You have computers for a certain number of operations, and not one more. You can train a large model on few tokens or a small one on many. Training a model with $N$ weights on $D$ tokens takes about $6 N D$ operations. So with a budget $C$, choosing $N$ also fixes $D = \frac{C}{6N}$. Which $N$ gives the lowest loss?

In 2022, Hoffmann and others trained 400 models and fitted a law to their losses:

$$L(N, D) = 1.69 + \frac{406.4}{N^{0.34}} + \frac{410.7}{D^{0.28}}$$

It showed that the large models of that time were far too large for the little that they had read. Chinchilla, with 70 billion weights and 1.4 trillion tokens, beat a model four times its size that had cost the same.

Write `best_split(flops)`, which returns the pair $(N, D)$ with the lowest loss for this budget. `loss(N, D)` is in the starter. The best $\ln N$ lies between $\ln 10^3$ and $\ln 10^{15}$, and the loss has a single valley over $\ln N$.

### Example

Three budgets, and the loss that each can reach. The last one is that of Chinchilla.

```python
for flops in (1e19, 1e21, 5.9e23):
    N, D = best_split(flops)
    sizes = f"{N:.2g} weights, {D:.2g} tokens"
    print(f"{sizes}, {D / N:.0f} per weight, loss {loss(N, D):.2f}")
print(f"{loss(280e9, 300e9):.3f} for 280 billion weights and 300 billion tokens")
```

```text output
2.3e+08 weights, 7.3e+09 tokens, 32 per weight, loss 2.99
1.8e+09 weights, 9.1e+10 tokens, 50 per weight, loss 2.33
3.3e+10 weights, 3e+12 tokens, 93 per weight, loss 1.93
1.993 for 280 billion weights and 300 billion tokens
```

### Rules

- $6 N D$ is exactly `flops`, up to rounding.
- The loss may be higher than the lowest possible one by at most $10^{-9}$, and $N$ may be off by 0.1 %.
- Any method is fine: a search or a formula.

### Hints

<details>
<summary>Hint 1: a valley with one bottom</summary>

If a function has a single valley, look at two points inside of the range. The end on the side of the higher one can be cut away. Repeat it until the range is tiny.

</details>

<details>
<summary>Hint 2: or set the derivative to 0</summary>

Put $D = C/(6N)$ into the law. What is left is a sum of a constant and two powers of $N$, one falling and one rising. Its derivative is short.

</details>

## Theory

### The formula

With $D = \frac{C}{6N}$, the law becomes $1.69 + A N^{-\alpha} + B \left(\frac{6N}{C}\right)^{\beta}$. The derivative is 0 where

$$\alpha A N^{-\alpha} = \beta B \left(\frac{6N}{C}\right)^{\beta} \quad\Longrightarrow\quad N^{\alpha + \beta} = \frac{\alpha A}{\beta B}\left(\frac C6\right)^{\beta}$$

So $N$ grows with $C^{\beta/(\alpha+\beta)} = C^{0.45}$ and $D$ with $C^{0.55}$: nearly the same exponent. Ten times the budget means about three times the weights and three and a half times the tokens.

### Twenty tokens per weight

The paper itself recommends about 20 tokens for each weight. That number came from another way of measuring. The fitted law gives a ratio that is higher and grows with the budget, as the example shows. All of these are averages over noisy runs, and the valley is flat: twice the ideal size raises the loss by less than a hundredth. So the ratio is a guide and no law of nature.

## Explanation

The solution searches the valley with the golden section or cuts it in three. After 200 cuts, the range is smaller than the last digit of a float.

The search works on $\ln N$ and not on $N$. In amounts, nearly the whole range from $10^3$ to $10^{15}$ would lie at the upper end.

What this answer leaves out is the time after the training. A model that answers millions of people every day should be [smaller and read more](txf-llmeng-chinchilla-scaling-laws).

## Afterwards

<details>
<summary>What did Chinchilla show about how to spend a budget for training?</summary>

Weights and tokens should grow together, about equally fast. The models before it had too many weights for what they had read.

</details>

<details>
<summary>How many operations does it take to train N weights on D tokens?</summary>

About 6ND: two for each weight and token on the way forward, and four on the way back.

</details>
