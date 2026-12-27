---
name: dl-tensor-assemble-linear-layer-and-attention
title: A linear layer from its parts
tags: [deep-learning, tensor-ops]
difficulty: Intermediate
---

## Statement

A linear layer is two arrays that need a gradient, and one line of arithmetic. What makes it pleasant to use is what it does around that line: it starts with weights of the right size, and it says what is wrong when something does not fit.

A tensor is a record here, as in [What a result inherits](dl-tensor-gradient-tracking): a dictionary with `"data"`, `"device"` and `"requires_grad"`. Write two functions.

`init_linear_params(rng, in_features, out_features, device="cpu")` returns `{"W": record, "b": record}`:

| | shape | starts as |
| --- | --- | --- |
| `W` | `(in_features, out_features)` | normal, mean 0, deviation $\sqrt{2 / \text{in}}$ |
| `b` | `(out_features,)` | zeros |

`linear_forward(x, params)` returns a new record with

```text
     x        @      W      +    b     =      y
(batch, in)      (in, out)     (out,)    (batch, out)
```

### Example

Two examples with three features each. The bias is added to both rows.

```python
def record(numbers, requires_grad):
    data = np.array(numbers, dtype=np.float32)
    return {"data": data, "device": "cpu", "requires_grad": requires_grad}

W = record([[1, 0], [0, 1], [1, 1]], True)
b = record([10, 20], True)
x = record([[1, 2, 3], [4, 5, 6]], False)
y = linear_forward(x, {"W": W, "b": b})
print(y["data"], y["requires_grad"])
```

```text output
[[14. 25.]
 [20. 31.]] True
```

### Rules

- Draw `W` with a single call of `rng.normal` in the shape above, then turn it into `float32`. `b` is `float32` too. Both records are on `device` and require a gradient.
- `linear_forward` raises a `ValueError` when `x`, `W` and `b` are not all on one device, and also when the last length of `x` is not the first length of `W`. That message names both lengths.
- The result requires a gradient if `x`, `W` or `b` does.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two halves</summary>

Begin with the arithmetic for the example above, without any checks. Which axis of `x` meets which axis of `W`, and why does `b` need no reshaping?

</details>

<details>
<summary>Hint 2: three devices at once</summary>

You could compare them in pairs. A set of the three names is shorter: how many elements does it have when all is well?

</details>

<details>
<summary>Hint 3: one of three</summary>

The rule for the gradient is the one from the addition of two records, now over three. `any` takes it over a loop through the records, and gives a boolean.

</details>

## Theory

### Why the weights start at this size

A number of the output is a sum of `in` products $w_i x_i$. With independent weights of mean 0, the variances add up:

$$\operatorname{Var}(y) = \text{in} \cdot \operatorname{Var}(w) \cdot \mathbb{E}[x^2]$$

With $\operatorname{Var}(w) = 1$, a layer with 512 inputs would multiply the variance by 512, and ten layers by $512^{10}$. A ReLU before the layer sets half of the numbers to 0, which halves $\mathbb{E}[x^2]$. So $\operatorname{Var}(w) = 2 / \text{in}$ makes up for both, and the numbers keep their size from layer to layer.

## Explanation

The checks come first, so a mistake is reported in terms of the layer and not as a failed product somewhere inside. A record without a gradient is a legal input, and so is a frozen layer: only if none of the three requires a gradient does the result go without.

`torch.nn.Linear` stores its weight the other way around, as `(out_features, in_features)`, and computes `x @ W.T + b`. The result is the same. Its default start is another one too: uniform between $-1/\sqrt{\text{in}}$ and $1/\sqrt{\text{in}}$, a variance of $1 / (3\,\text{in})$.

## Afterwards

<details>
<summary>Why is the standard deviation of the weights $\sqrt{2 / \text{in}}$?</summary>

Each output adds up `in` products, so its variance grows with `in`, and a ReLU halves the mean square of the inputs. $2 / \text{in}$ cancels both, and the size of the numbers stays the same from layer to layer.

</details>

<details>
<summary>How many parameters does a linear layer from 768 to 3072 features have?</summary>

`768 * 3072 + 3072` = 2,362,368: one weight for each pair, and one bias for each output.

</details>

<details>
<summary>In which shape does `torch.nn.Linear(3, 5)` store its weight?</summary>

`(5, 3)`, output first. It computes `x @ W.T + b`.

</details>
