---
name: vision-vit-classification-head
title: From patches to a class (a whole vision transformer)
tags: [deep-learning, computer-vision, transformers, classification]
difficulty: Advanced
---

## Statement

A transformer reads a list of vectors. To make it read pictures, one cuts the picture into patches and [turns each into a vector](vision-vit-patch-embedding). One question is left: which of the many vectors at the end tells the class? The vision transformer adds one more at the start, the *class token*. It belongs to no patch, and its job is to collect.

You put the whole network together. `params` is a dictionary with everything that is learned:

| key | shape |
| --- | --- |
| `"kernel"`, `"bias"` | for `patch_embedding`, $(D, C, p, p)$ and $(D,)$ |
| `"cls"` | the class token, $(D,)$ |
| `"positions"` | $(1 + N, D)$, for the class token and the $N$ patches |
| `"blocks"` | a list of dictionaries for `stack_transformer_blocks` |
| `"gamma"`, `"beta"` | for the last `layer_norm_forward`, $(D,)$ each |
| `"head"`, `"head_bias"` | the last linear layer, $(K, D)$ and $(K,)$ |

Write three functions:

- `tokens(image, params)` returns the vectors that go into the transformer, $(1 + N, D)$: the class token in front, then the patches of `image`, $(C, H, W)$, and to all of them the positions are added.
- `features(image, num_heads, params)` sends them through the blocks and the last layer norm. The result is $(1 + N, D)$.
- `classify(image, num_heads, params, pool="cls")` returns the probabilities of the $K$ classes, $(K,)$. With `"cls"`, the linear layer reads the class token. With `"mean"`, it reads the mean of all patches, without the class token. Then follows a softmax.

The starter brings `patch_embedding`, `stack_transformer_blocks` and `layer_norm_forward`. `random_params(...)` makes a small network that has learned nothing yet.

### Example

```python
params = random_params(C=3, side=32, p=8, D=16, layers=2, classes=4, seed=0)
image = np.random.default_rng(1).normal(size=(3, 32, 32))
print("vectors:", tokens(image, params).shape)
print("class token:", classify(image, 2, params).round(3))
print("mean:       ", classify(image, 2, params, pool="mean").round(3))
mixed = np.concatenate([image[:, :, 16:], image[:, :, :16]], axis=2)
print("halves swapped:", classify(mixed, 2, params).round(3))
params["positions"][1:] = 0
print("no positions:  ", classify(image, 2, params).round(3))
print("halves swapped:", classify(mixed, 2, params).round(3))
```

```text output
vectors: (17, 16)
class token: [0.436 0.14  0.257 0.167]
mean:        [0.333 0.227 0.222 0.217]
halves swapped: [0.446 0.134 0.256 0.164]
no positions:   [0.416 0.144 0.263 0.177]
halves swapped: [0.416 0.144 0.263 0.177]
```

### Rules

- `stack_transformer_blocks` wants a batch, $(B, T, D)$. Here there is one picture.
- The class token gets a position as well, the first one.
- The scores can be large without an overflow in the softmax.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a batch of one</summary>

`x[None]` adds an axis in front, and `[0]` takes it away again.

</details>

<details>
<summary>Hint 2: a safe softmax</summary>

Subtract the largest score from all scores first. The result does not change, and no exponent is above 0.

</details>

## Explanation

The class token starts as the same vector for every picture. In each block it asks all patches and takes in what fits its question. So after the last block it is a summary that was made for this one purpose. Nothing in the network treats it differently from the patches. It is special only because the linear layer reads it.

A mean over all patches does the job, too, and many newer models use it. The paper found both to be about equally good, if the learning rate is chosen for each. The class token is a habit from language models, where BERT reads the class of a sentence in the same way.

The last lines of the example show what the positions are for. Without them, the network cannot tell a picture from the same patches in another order: attention sees a set. With them, the swapped picture gives another answer. They are learned vectors, one for each place, and if a picture is larger than those in the training, [they have to be stretched](vision-vit-cls-position-embedding).

Compare this with a network of convolutions. There, neighborhood is built into every filter. Here, the first layer already lets every patch look at every other one, and the network has to learn from data what "next to" means. This is why vision transformers need more pictures, and why they get better than convolutions when there are enough.

## Afterwards

<details>
<summary>What is the class token?</summary>

A learned vector that is put in front of the patches. It takes part in the attention like all others, and at the end the class is read from it.

</details>

<details>
<summary>How else can one get one vector from all the patches?</summary>

By taking their mean. It works about as well.

</details>

<details>
<summary>What would happen without the positions?</summary>

The network would see a set of patches without an order. The same patches in another arrangement would get exactly the same answer.

</details>
