---
name: inference-trt-optimization
title: "Fold the batch norm into the layer before it"
tags: [inference, batch-norm, optimization]
difficulty: Intermediate
---

## Statement

After training, a batch norm layer has nothing left to measure. It uses fixed numbers: for each channel it subtracts a mean, divides by a spread, multiplies by a gain and adds a shift. That is a linear function, and the layer before it is one too. Two linear functions in a row are one. So the batch norm can disappear, and the network gives the same outputs with fewer steps. Every optimizer for fast inference does this first.

$$y = \gamma\;\frac{(Wx + b) - \mu}{\sqrt{\sigma^2 + \varepsilon}} + \beta \;=\; W'x + b'$$

- `fold_batchnorm(W, b, gamma, beta, mean, var, eps=1e-5)` returns $(W', b')$. The first axis of `W` belongs to the output channels, `(out, in)` for a linear layer and `(out, in, h, w)` for a convolution. All other arrays are `(out,)`.
- `fold_network(layers)` takes a list of layers and returns the shorter list. A layer is a tuple: `("linear", W, b)`, `("conv", W, b)`, `("batchnorm", gamma, beta, mean, var)` or `("relu",)`. Every batch norm directly behind a linear layer or a convolution is folded into it.

### Example

Two layers become one, and the result for an input stays the same.

```python
W, b = np.array([[1.0, 2.0], [0.0, 1.0]]), np.array([1.0, 0.0])
gamma, beta = np.array([2.0, 1.0]), np.array([0.0, 5.0])
mean, var = np.array([3.0, 1.0]), np.array([4.0, 0.25])
x = np.array([1.0, 1.0])
print(gamma * (W @ x + b - mean) / np.sqrt(var + 1e-5) + beta)
W2, b2 = fold_batchnorm(W, b, gamma, beta, mean, var)
print(W2 @ x + b2)
norm = "batchnorm", gamma, beta, mean, var
folded = fold_network([("linear", W, b), norm, ("relu",)])
print([layer[0] for layer in folded])
```

```text output
[0.99999875 5.        ]
[0.99999875 5.        ]
['linear', 'relu']
```

### Rules

- A batch norm behind anything else, such as a ReLU or at the start, stays where it is.
- If two of them follow one linear layer, both are folded.
- The arrays and the list that are passed in stay as they were. The original network can still be used.

### Hints

<details>
<summary>Hint 1: multiply it out</summary>

Write the formula as something times $x$ plus something without $x$. Which factor appears in both parts?

</details>

<details>
<summary>Hint 2: one factor per output</summary>

There is one factor for each output channel. Does it belong to a row or to a column of `W`? How do you give it as many axes as `W` has?

</details>

<details>
<summary>Hint 3: look back, not ahead</summary>

Go through the list and build a new one. When you meet a batch norm, what must the last layer of the new list be?

</details>

## Explanation

With $s = \gamma / \sqrt{\sigma^2 + \varepsilon}$, multiplying out gives $W' = s\,W$ and $b' = s\,(b - \mu) + \beta$. The factor $s$ belongs to an output channel, so it scales a row of `W`. A square matrix hides the mistake of scaling columns, which would compute something else without any error.

For a convolution it is the same: the kernel is linear, and all places of the image share the numbers of their channel. `s.reshape(-1, 1, 1, 1)` does it, and written with `W.ndim` it holds for every number of axes.

Looking at the last layer of the new list, and not at the next one of the old list, handles two batch norms in a row without extra work.

A batch norm behind a ReLU cannot be folded backward, since the ReLU is not linear. It could be folded forward, into the linear layer that comes next. Real optimizers do that as well.

The folded network can no longer be trained in the usual way, and it depends on the frozen averages. Folding in training mode, where the batch norm still uses the numbers of each batch, gives wrong results. PyTorch has `torch.ao.quantization.fuse_modules`, TensorRT and ONNX Runtime do it while loading a model.

## Afterwards

<details>
<summary>Why can a batch norm be folded into the layer before it after training?</summary>

Its mean and variance are fixed then, so it is a linear function of each channel. Two linear functions in a row are one.

</details>

<details>
<summary>What happens to W and b when a batch norm is folded in?</summary>

With s = γ / √(σ² + ε): each row of W is multiplied by its s, and b becomes s · (b − μ) + β.

</details>
