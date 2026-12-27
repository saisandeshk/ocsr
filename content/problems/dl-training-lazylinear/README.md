---
name: dl-training-lazylinear
title: A layer that waits for its first input
tags: [deep-learning, layers, software]
difficulty: Intermediate
---

## Statement

How many features come out of a convolutional network when it is flattened? You can work it out from the size of the image, the strides and the padding, and do it again after every change. Or you let the layer find out: `torch.nn.LazyLinear` is told only the number of its outputs, and creates its weight when the first input arrives.

Write the class `LazyLinear`, a [module](dl-training-module-base-class).

`LazyLinear(out_features, weight_init=None, bias_init=None)` takes two functions that make the first values:

| call | returns |
| --- | --- |
| `weight_init(in_features, out_features)` | an array `(out_features, in_features)` |
| `bias_init(out_features)` | an array `(out_features,)` |

Where one is not given, the layer starts with zeros in that shape.

`forward(x)` takes `x` of shape `(..., in_features)` and returns `(..., out_features)`. On the first call, it creates `self.weight` and `self.bias` and registers both as parameters, under the names `"weight"` and `"bias"`. Later calls use what is there.

### Example

Before the first input there is nothing to train. After it, the layer knows that it has 7 inputs.

```python
layer = LazyLinear(3)
print(layer.weight, len(layer.parameters()))
print(layer.forward(np.ones((5, 7))).shape)
print(layer.weight.shape, len(layer.parameters()))
```

```text output
None 0
(5, 3)
(3, 7) 2
```

### Rules

- `weight` and `bias` are `None` until the first call of `forward`.
- The two functions are called once each, on the first call and never again. By the second, training may have changed the weight.
- `Module` and `linear_forward(x, weight, bias)` come with the starter.

### Hints

<details>
<summary>Hint 1: when is it the first call</summary>

You need no counter. Which attribute tells you whether the layer has been set up?

</details>

<details>
<summary>Hint 2: how many features</summary>

`x` may be `(batch, in)` or `(batch, tokens, in)`. Which entry of `x.shape` is the right one for both?

</details>

<details>
<summary>Hint 3: the functions that are not given</summary>

The constructor can put a function of its own in place of a missing one. Then `forward` calls `self.weight_init` in any case, and does not need to know which it is.

</details>

## Explanation

The constructor only takes notes. The work is done on the first call, behind `if self.weight is None`. Leave this out, and every call starts again with fresh weights: the loss goes nowhere, and nothing raises an error.

The convenience has a price. Up to the first input, `parameters()` is empty. An optimizer that is made too early, with `SGD(layer.parameters())`, gets an empty list and trains nothing. In PyTorch you make one forward pass with a small batch of zeros first, and then build the optimizer.

Zeros are a harmless start for a single layer or for the last one. In a hidden layer they are not: all units compute the same, get the same gradient, and stay copies of each other. That is why the layer takes a `weight_init`.

`torch.nn.LazyLinear` starts like `torch.nn.Linear`, with small random numbers, and turns itself into an ordinary `Linear` after the first call.

## Afterwards

<details>
<summary>What do you have to do before you give the parameters of a lazy layer to an optimizer?</summary>

Send one batch through the network. Before that the weights do not exist, and the optimizer would not know about them.

</details>

<details>
<summary>Why must the weights of a hidden layer not all start at 0?</summary>

All units would compute the same output and get the same gradient, so they would stay equal for good. Random values make them different from the start.

</details>
