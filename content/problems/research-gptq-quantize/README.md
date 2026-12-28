---
name: research-gptq-quantize
title: Round one weight, and let the others make up for it
tags: [quantization, linear-algebra]
difficulty: Advanced
---

## Statement

If you round all weights of a layer to the nearest step, each error stays where it is. But the inputs of a layer go together, so the weights that are *not yet* rounded can take back a part of the damage. Round the first weight, adjust all others, round the second one, adjust the rest, and so on. That is the idea of *GPTQ*, with which large models are stored in 4 bits.

How to adjust them follows from the [error of the output](research-gptq-error), $(w' - w)^\top H (w' - w)$. Suppose that weight $i$ was moved by $e = q - w_i$. The best answer of the others that are still free is

$$w_j \leftarrow w_j + e \cdot \frac{G_{ji}}{G_{ii}}, \qquad G = (H_{\text{free}})^{-1}$$

where $H_{\text{free}}$ is $H$ with the rows and columns of the weights $i$ to $D - 1$ only, those that were still free before this step.

Write `round_in_order(w, H, scale)`. `w` holds the $D$ weights of one output, and `H` is $(D, D)$, symmetric and invertible. Go through the weights from the first to the last. Round the *present* value of weight $i$ to the nearest multiple of `scale`, with `np.rint`, and adjust the weights after it. Return the $D$ rounded weights.

### Example

The 32 inputs come from only four causes, so they go together. The error of the output falls to a fraction, although some weights end up further from their old values.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(600, 4)) @ rng.normal(size=(4, 32))
X += 0.5 * rng.normal(size=(600, 32))
H, w = X.T @ X / 600, rng.normal(size=32)
near, smart = 0.5 * np.rint(w / 0.5), round_in_order(w, H, 0.5)
error = lambda v: round(float((v - w) @ H @ (v - w)), 3)
print(error(near), error(smart))
print(np.abs(near - w).max().round(2), np.abs(smart - w).max().round(2))
```

```text output
3.971 0.378
0.24 0.59
```

### Rules

- There is no limit for the whole numbers, as if there were enough bits.
- The last weight has no others left. It is only rounded.
- `w` and `H` are not changed.

### Hints

<details>
<summary>Hint 1: which part of H?</summary>

Before step $i$, the weights $0$ to $i - 1$ are fixed. `H[i:, i:]` belongs to those that are left. In its inverse, the present weight has the number 0.

</details>

<details>
<summary>Hint 2: one step</summary>

Four things in this order: the rounded value, how far it lies from the present one, the inverse, and the correction of all weights from $i$ on. What happens to weight $i$ itself if you correct it with the same formula?

</details>

## Theory

### Where the correction comes from

Let $d$ be the changes of the free weights, with $d_i = e$ given. Minimize $d^\top H d$ under this condition. With a Lagrange multiplier, $2 H d = \lambda\, u_i$, where $u_i$ is 1 at place $i$ and 0 elsewhere. So $d = \frac\lambda2 G u_i$ is a multiple of column $i$ of $G$. From $d_i = e$ follows

$$d_j = e\, \frac{G_{ji}}{G_{ii}}$$

For $j = i$, that is $e$ itself. The error that this step costs is $e^2 / G_{ii}$.

If the inputs had nothing to do with each other, $H$ and $G$ would be diagonal, all corrections would be 0, and the method would be plain rounding.

### Getting it fast

Inverting a new table in each step takes $D^4$ operations for each output. The paper avoids it: the inverse for the remaining weights can be had from the one before with $D^2$ operations, and it is the same for all outputs of the layer, since $H$ depends on the inputs only. That is why a layer with 4,096 inputs takes seconds.

## Explanation

The loop overwrites its own copy of the weights. After step $i$, weight $i$ is a multiple of `scale`, because the correction moves it by exactly $e$.

The result depends on the order. The later a weight comes, the more errors it has collected, and the last one pays for all. Some versions begin with the inputs that have the largest $H_{ii}$.

In practice, $H$ is often not invertible, for example when an input is always 0. One adds a small number to its diagonal, a hundredth of its mean.

[AWQ](research-gptq-dequantize) reaches a similar quality in another way: it does not correct errors, but keeps them away from the weights that matter.

## Afterwards

<details>
<summary>What does GPTQ do after it has rounded a weight?</summary>

It changes the weights that are not rounded yet, so that the output of the layer changes as little as possible. How, follows from how the inputs go together.

</details>

<details>
<summary>When does this bring nothing over plain rounding?</summary>

When the inputs of the layer have nothing to do with each other. Then no weight can make up for the error of another one.

</details>
