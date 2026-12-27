---
name: vision-cnn-full-classifier
title: From pixels to a probability
tags: [deep-learning, computer-vision, cnn]
difficulty: Intermediate
---

## Statement

This is a whole image classifier. Blocks of convolution, ReLU and pooling turn an image into a few small maps, the maps are laid out in a row, a linear layer gives a score to each class, and softmax turns the scores into probabilities. With labels at hand, you also get the loss that training would lower.

Write `full_cnn_classifier(images, kernels, fc_weight, fc_bias, labels=None, pool_size=2)`.

| | shape |
| --- | --- |
| `images` | `(N, C, H, W)` |
| `kernels` | a list with one `(F, C, k, k)` for each block |
| `fc_weight`, `fc_bias` | `(classes, features)` and `(classes,)` |
| `labels` | `(N,)`, the right classes as whole numbers, or `None` |

Without labels it returns `probs`, `(N, classes)`. With labels it returns the pair `(probs, loss)`, where `loss` is the mean cross-entropy as a `float`:

$$\text{loss} = -\frac{1}{N} \sum_{n=1}^{N} \log p_{n,\, \text{label}_n}$$

The starter brings your earlier work along: `stack_cnn_blocks(image, kernels, pool_size)` for one image, `flatten(x)`, `linear_forward(x, weight, bias)` and `softmax_forward(x)`, which works on the last axis.

### Example

A network without any training. One filter looks for upright lines and one for level lines, and each class adds up the answers of its filter. It tells the two images apart.

```python
upright = np.zeros((1, 6, 6))
upright[0, :, 2] = 1.0
images = np.stack([upright, upright.transpose(0, 2, 1)])

line = np.array([[-1.0, 2.0, -1.0]] * 3)
kernels = [np.array([[line], [line.T]])]
fc_weight = np.array([[0.2] * 4 + [0.0] * 4, [0.0] * 4 + [0.2] * 4])
probs, loss = full_cnn_classifier(
    images, kernels, fc_weight, np.zeros(2), np.array([0, 1])
)
print(probs.round(3), round(loss, 3))
```

```text output
[[0.917 0.083]
 [0.083 0.917]] 0.087
```

### Rules

- The loss is right for every score. If the right class lies 1000 below another one, the loss is 1000. It is not infinite, and not cut off at some limit.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the shapes along the way</summary>

Write down the shape after each step for one image: behind the blocks, and behind `flatten`. `linear_forward` takes one row for each image. How do you get from single rows to an array `(N, features)`?

</details>

<details>
<summary>Hint 2: when a probability is 0</summary>

`probs` has a 0 where a score lies 1000 below another one, and its logarithm is minus infinity. The scores still know the distance. Start the loss from them, and not from `probs`.

</details>

<details>
<summary>Hint 3: the loss from the scores</summary>

$\log p_k = x_k - \log \sum_j e^{x_j}$. Subtract the largest score of each row first, and no exponential overflows. For the right class of every row, index with two arrays: the numbers of the rows and the labels.

</details>

## Explanation

The network is a chain of functions that you have written one by one, and the only new thing is the care at its end. `probs` is for people to look at. The loss is taken from the scores, where nothing has been rounded to 0 yet. Cutting the probabilities off at $10^{-12}$, as is often done, hides the infinity, but the loss is then 27.6 at most and its gradient 0, exactly where the network is most wrong.

The images go through the blocks one at a time, because our convolution takes a single image. A library sends the whole batch through at once.

It is worth counting the parameters. The blocks hold `F * C * k * k` weights each, whatever the size of the image. The linear layer needs one weight for each class and feature, and the features grow with the image. In AlexNet and VGG, most of the weights sit in the linear layers for this reason. Later networks take the mean over each map first, so only one feature is left for each channel, and the size of the image no longer matters.

In PyTorch the model returns the scores, and `F.cross_entropy(logits, labels)` does the rest. If you put a softmax at the end of the model as well, it is applied twice: the model still learns, but slowly, and nothing warns you.

## Afterwards

<details>
<summary>What goes into `torch.nn.functional.cross_entropy`, the scores or the probabilities?</summary>

The scores. It applies the softmax itself, in a form that stays exact when a probability rounds to 0.

</details>

<details>
<summary>What is wrong with a loss computed from `np.clip(probs, 1e-12, 1)`?</summary>

It is cut off at 27.6, and the gradient behind the cut is 0. An example that is badly wrong teaches the network nothing.

</details>

<details>
<summary>Which part of a CNN with a linear layer at the end depends on the size of the image?</summary>

The linear layer, because the number of features grows with the maps. The convolutions have the same weights for every size.

</details>
