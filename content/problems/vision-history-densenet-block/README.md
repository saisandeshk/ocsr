---
name: vision-history-densenet-block
title: Every layer sees all earlier ones (DenseNet)
tags: [deep-learning, computer-vision, convolution]
difficulty: Intermediate
---

## Statement

In an ordinary network, a layer sees only what the layer before it has made. If a later layer needs an edge that the first one found, everybody in between has to pass it on. DenseNet keeps everything instead. Each layer gets the maps of *all* layers before it, side by side, and adds a few of its own.

Write two functions:

- `dense_block(x, kernels)` sends the maps `x`, $(C_0, H, W)$, through a list of layers. Layer $l$ takes all maps that exist so far, puts a frame of one row or column of zeros around them, applies its filters of 3 by 3 and a ReLU, and its new maps are appended behind the others. `kernels[l]` has the shape $(g_l,\; C_0 + g_0 + \dots + g_{l-1},\; 3,\; 3)$. The result holds all maps, $(C_0 + \sum_l g_l,\, H,\, W)$.
- `weights(C_0, g, layers)` returns how many weights the filters of such a block have, without biases, if every layer adds $g$ maps.

`conv2d_multi_filter(image, kernel)` and `relu_forward(x)` are there for you.

### Example

Each layer adds one map, the sum of all maps so far at every pixel. So the numbers show who has seen whom.

```python
def add_all(maps):
    kernel = np.zeros((1, maps, 3, 3))
    kernel[:, :, 1, 1] = 1
    return kernel

x = np.ones((1, 2, 2))
out = dense_block(x, [add_all(1), add_all(2), add_all(3), add_all(4)])
print("each map at one pixel:", out[:, 0, 0])
print(f"six layers, from 64 to 256 maps: {weights(64, 32, 6):,} weights")
print(f"six ordinary layers of 256 maps: {6 * 9 * 256 * 256:,} weights")
```

```text output
each map at one pixel: [1. 1. 2. 4. 8.]
six layers, from 64 to 256 maps: 248,832 weights
six ordinary layers of 256 maps: 3,538,944 weights
```

### Rules

- The layers can add different numbers of maps.
- The first maps of the result are those of `x`, unchanged.
- With an empty list of layers, the result is `x`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one array that grows</summary>

Keep all maps in one array, and append after each layer with `np.concatenate(..., axis=0)`.

</details>

<details>
<summary>Hint 2: the frame</summary>

`np.pad(x, ((0, 0), (1, 1), (1, 1)))` puts zeros around each map, and adds no map.

</details>

## Explanation

The first output doubles: 1, 1, 2, 4, 8. If a layer saw only the one before it, all maps would be 1.

Because nothing gets lost, a layer has to add only what is new. A few maps are enough, for example $g = 32$, the *growth rate*. An ordinary network of 256 maps makes all 256 anew in each layer, even those that are needed again as they were. The example shows the difference: six dense layers end with 256 maps, for a fraction of the weights.

[ResNet](vision-modern-residual-block) has shortcuts as well, but it *adds* the input to the output. Afterwards, one cannot tell any more what came from where. DenseNet puts them side by side, and later layers choose for themselves. Both give the gradient a short way to the early layers. Here, the loss is one step away from every layer of the block.

The price is paid in memory, not in weights. All maps have to be kept until the end of the block, and the number of inputs grows with each layer. So real networks have several blocks. Between them, a convolution of 1 by 1 halves the number of maps, and pooling halves their size. Inside of a block, too, a convolution of 1 by 1 first brings the many inputs down to $4g$.

## Afterwards

<details>
<summary>How many maps go into layer number 5 of a block that starts with 64 maps and adds 32 with each layer?</summary>

$64 + 4 \cdot 32 = 192$, since four layers came before.

</details>

<details>
<summary>What is the difference between the shortcuts of ResNet and DenseNet?</summary>

ResNet adds the input to the output, and both are mixed. DenseNet puts them side by side, so every earlier map stays as it was.

</details>

<details>
<summary>Why do dense layers need only a few filters?</summary>

They do not have to pass on what earlier layers found. All of it is still there, and each layer adds only something new.

</details>
