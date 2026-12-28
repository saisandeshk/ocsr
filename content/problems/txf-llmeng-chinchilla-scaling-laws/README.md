---
name: txf-llmeng-chinchilla-scaling-laws
title: A model that will be used a lot
tags: [scaling-laws, cost]
difficulty: Intermediate
---

## Statement

For a given budget of the *training*, there is a [best size](research-chinchilla-optimal-tokens). But a model is trained once and then used for years. Each token that it reads or writes later costs $2N$ operations. A smaller model that reached the same quality by reading more would be cheaper every day. How much smaller should it be?

Take the law of the loss that Hoffmann and others measured,

$$L(N, D) = 1.69 + \frac{406.4}{N^{0.34}} + \frac{410.7}{D^{0.28}}$$

and a loss that the model has to reach. Write

- `tokens_for(N, target)`: the number of tokens $D$ after which a model with $N$ weights has exactly this loss. If its first two terms alone are not below the target, it will never get there: return `math.inf`.
- `cheapest_size(target, used, sizes)`: from the list `sizes`, the one with the fewest operations in its whole life, $6 N D + 2 N \cdot \text{used}$, where `used` is the number of tokens that it will process after the training. If several cost the same, the first one. If none reaches the target, raise a `ValueError`.

### Example

The same quality, for a model that is only studied and for one that the world uses.

```python
sizes = [1e9 * 1.1**k for k in range(60)]
target = 2.15
for used in (0, 1e13, 1e15):
    N = cheapest_size(target, used, sizes)
    D = tokens_for(N, target)
    print(f"{used:.0e} used: {N / 1e9:.2f}e9 weights, {D / 1e12:.2f}e12 tokens")
```

```text output
0e+00 used: 4.59e9 weights, 0.31e12 tokens
1e+13 used: 1.46e9 weights, 1.93e12 tokens
1e+15 used: 1.00e9 weights, 6.52e12 tokens
```

### Rules

- `target` is a float above 1.69.
- The results may be off by rounding only.

### Hints

<details>
<summary>Hint 1: solve for D</summary>

Bring everything without $D$ to the other side. What is left has to be positive, or there is no solution. Then undo the power.

</details>

<details>
<summary>Hint 2: sizes that never get there</summary>

Their number of tokens is infinite, so their cost is infinite as well, and they lose every comparison by themselves.

</details>

## Theory

### Two ways to the same loss

Every pair $(N, D)$ with the same loss lies on a curve. On its left, small models read enormous amounts, and there is an end: below some size, no amount of reading is enough, because $\frac{406.4}{N^{0.34}}$ alone is too much. On its right, large models read little.

The training costs $6ND$, and its cheapest point is somewhere in the middle of the curve. The use costs $2N$ per token and always pulls to the left. The more a model is used, the more it pays to read far beyond the 20 tokens per weight that are ideal for the training alone.

### What people really do

The first LLaMA models had 7 billion weights and read a trillion tokens, 143 per weight. Later ones of this size read more than 15 trillion, 1,900 per weight. Seen from the training alone, that is a waste. Seen from millions of users with small computers, it is a bargain.

There is a limit that the law does not know: the amount of good text. At some point, the model reads the same pages again, and that helps less each time.

## Explanation

The solution compares a list of sizes. The cost has a single valley over $\ln N$, so a [search](research-chinchilla-optimal-tokens) would do as well.

`min` with a `key` returns the first of several equal ones. If the smallest cost is infinite, no size fits.

The counts leave out that reading a prompt and writing an answer run at very different speeds, and that memory costs money too. Both pull in the same direction: to smaller models.

## Afterwards

<details>
<summary>Why is a model that many people will use trained on more tokens than is ideal for the training?</summary>

It can then be smaller for the same quality, and each token that it writes later costs less. With enough use, that saves more than the longer training costs.

</details>

<details>
<summary>Can a small model reach any loss if it only reads enough?</summary>

No. The law has a part that depends on the size alone. If this part lies above the target, no amount of text helps.

</details>
