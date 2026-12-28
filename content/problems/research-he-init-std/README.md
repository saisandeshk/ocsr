---
name: research-he-init-std
title: Measure, then correct the weights
tags: [initialization, training]
difficulty: Intermediate
---

## Statement

There is a [formula for the size of the first weights](dl-training-weight-initialization), with a factor of $\sqrt2$ for ReLU. It assumes that half of the units are off, that the inputs have the mean 0 and the length 1, and that no pooling or other step lies in between. In a real network, some of this is always wrong. Then there is another way: send a batch of data through the layers, *measure* how large the numbers are, and correct each layer before going on to the next.

Write `measured_init(X, widths, act, rng, target=1.0)` for layers $z_l = h_{l-1} W_l$, $h_l = a(z_l)$ with $h_0 = X$. `X` has the shape $(N, D_0)$ and `widths` lists the widths $D_1, \ldots, D_L$. For one layer after the other:

1. Draw $W_l$ from a standard normal distribution: `rng.normal(size=(D, width))`.
2. Compute $z_l$ and the standard deviation of *all* its numbers together.
3. Divide $W_l$ by this standard deviation, and multiply it by `target`, so that $z_l$ has the standard deviation `target`.
4. Go on with the output of the corrected layer.

Return the list of the weights and the list of the outputs' standard deviations, that is, of each $h_l$ after the correction.

### Example

An activation for which the table has no factor, and inputs that are far from normal.

```python
rng = np.random.default_rng(0)
X = rng.uniform(0, 255, size=(500, 100))
silu = lambda z: z / (1 + np.exp(-z))
weights, spread = measured_init(X, [64] * 30, silu, rng)
print(np.round(spread[:3] + spread[-3:], 2))
print([round(float(W.std()), 4) for W in weights[:3]])
```

```text output
[0.54 0.58 0.63 0.63 0.6  0.54]
[0.0007, 0.2242, 0.1994]
```

The first layer gets tiny weights, because the pixels are large. After 30 layers, the numbers are as large as after the first.

### Rules

- The weights are drawn from layer to layer, each with the shape $(D_{l-1}, D_l)$, and nothing else is drawn from `rng`.
- The standard deviations are floats. `X` is not changed.
- If the numbers of a layer do not scatter at all, there is nothing to correct: raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: no second pass</summary>

If all weights of a layer are multiplied by $c$, what happens to $z$? You need not compute the product again.

</details>

<details>
<summary>Hint 2: before or after the activation?</summary>

The standard deviation that is made equal to `target` is that of $z$, before the activation. The list that is returned is about $h$, after it.

</details>

## Theory

### Why the size has to be right in each layer

Suppose that each layer multiplies the size of the numbers by 0.9. After 30 layers, $0.9^{30} = 0.04$ is left. With 1.1, it is 17. The error is a power, so even a small one matters in a deep network, and it matters twice: the gradients on the way back go through the same factors.

A formula gets the factor right under its assumptions. Measuring gets it right for this network and this data. The order counts: layer 5 can be measured only when the layers 1 to 4 have their final weights.

### Is this still random?

Yes. Only one number per layer is changed, the common length of all weights. The directions stay as they were drawn, and that is what breaks the symmetry between the units.

## Explanation

Since $z = hW$ is linear in $W$, one can correct $z$ together with $W$ and saves the second product.

The method is known as LSUV (Mishkin and Matas, 2015), where the weights are also made orthogonal at the start. The idea of measuring on a batch is used in other places too, for instance to set the first values of a normalization layer.

Networks with normalization layers need it less: there, the size is corrected in every step, not only at the beginning. For all others, and for new activations, a look at the spread after each layer takes a minute and saves many failed runs.

## Afterwards

<details>
<summary>Why is it enough to change one number per layer to get a good start?</summary>

What matters for the signal is the size of the numbers after each layer. The size grows in proportion to the weights, so one common factor sets it. The random directions stay.

</details>

<details>
<summary>Why must the layers be measured one after the other?</summary>

What goes into a layer depends on all layers before it. They need their final weights first.

</details>
