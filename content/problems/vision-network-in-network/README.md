---
name: vision-network-in-network
title: A map for each class, and its mean is the score (Network in Network)
tags: [deep-learning, computer-vision, convolution, pooling]
difficulty: Intermediate
---

## Statement

In early networks for pictures, nearly all weights sat in the linear layers at the end. They are hard to explain, need a fixed size of the picture, and learn the training data by heart. *Network in Network* got rid of them. Its last layer has exactly one map for each class. The mean of a map is the score of the class, and the map itself shows where the evidence is.

Write three functions:

- `pointwise_mlp(x, layers)` sends every pixel of `x`, $(C, H, W)$, through the same small network. `layers` is a list of pairs `(kernel, bias)` with the shapes $(C_\text{out}, C_\text{in}, 1, 1)$ and $(C_\text{out},)$. Each layer is a convolution of 1 by 1 plus the bias. Between two layers there is a ReLU, after the last one there is none. The result is $(K, H, W)$ with $K$ as the maps of the last layer.
- `global_avg_pool(maps)` returns the mean of each map, $(K,)$.
- `nin_logits(x, layers)` puts the two together and returns the scores of all classes, $(K,)$.

`pointwise_conv(x, kernel)` is there for you.

### Example

Two "classes": *yellow*, which is red and green in the same pixel, and *blue*. The picture has a yellow spot at the top left and a larger blue one at the bottom right. No single layer can find yellow, since it takes an "and".

```python
picture = np.zeros((3, 5, 5))
picture[0, 0:2, 0:3] = 1
picture[1, 0:2, 1:4] = 1
picture[2, 2:5, 2:5] = 1
first = np.array([[1, 1, 0], [0, 0, 1]])[:, :, None, None], np.array([-1, 0])
second = np.array([[1, 0], [0, 1]])[:, :, None, None], np.array([0, 0])
maps = pointwise_mlp(picture, [first, second])
print(maps.astype(int))
print("scores for yellow and blue:", nin_logits(picture, [first, second]))
```

```text output
[[[0 1 1 0 0]
  [0 1 1 0 0]
  [0 0 0 0 0]
  [0 0 0 0 0]
  [0 0 0 0 0]]

 [[0 0 0 0 0]
  [0 0 0 0 0]
  [0 0 1 1 1]
  [0 0 1 1 1]
  [0 0 1 1 1]]]
scores for yellow and blue: [0.16 0.36]
```

### Rules

- `layers` has at least one pair.
- The pictures can have any height and width.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the bias of a map</summary>

`bias` has one number for each map. To add it to an array $(C_\text{out}, H, W)$, it needs the shape $(C_\text{out}, 1, 1)$.

</details>

<details>
<summary>Hint 2: where the ReLU goes</summary>

The ReLU belongs in front of every layer but the first. After the last layer, negative numbers must survive: they are evidence against a class.

</details>

## Theory

### A linear layer after the mean gives maps, too

Many later networks take the mean of $C$ feature maps $f_c$ first, and then use a linear layer with weights $w_{kc}$. The score of class $k$ is

$$s_k = \sum_c w_{kc} \cdot \frac{1}{HW} \sum_{i,j} f_{c,i,j} = \frac{1}{HW} \sum_{i,j} \Big( \sum_c w_{kc}\, f_{c,i,j} \Big)$$

Both are sums, so their order does not matter. The bracket on the right is a map: how much each place adds to the score of class $k$. So one can take a finished network and draw where it sees the dog, without training anything new. This is called a *class activation map*. It works only if nothing nonlinear stands between the mean and the score.

## Explanation

How much is saved? VGG-16 ends with 512 maps of 7 by 7. Its first linear layer has 102,764,544 weights, [three quarters of the whole network](research-vgg-conv-macs). A mean has none, and 1,000 class maps cost 512,000 with a convolution of 1 by 1.

The mean has a second effect. A linear layer has separate weights for a dog at the left and a dog at the right. It must see both to learn both. The mean does not care where the evidence is.

It has a price as well. A small object fills few pixels of its map, and the mean dilutes it: in the example, yellow gets less than blue only because its spot is smaller. The layers before must have a large enough view to make up for that.

The name comes from the first function. A usual filter is a linear function of its window. Here each filter is followed by a small network at every pixel, a network inside the network. Today one says [convolution of 1 by 1](vision-modern-pointwise-conv).

## Afterwards

<details>
<summary>How does the network show where it sees a class?</summary>

The last layer has a map for each class, and the score is the mean of this map. High values in it are the places that speak for the class.

</details>

<details>
<summary>Why does a linear layer at the end need a fixed size of the picture, and global average pooling not?</summary>

A linear layer has a weight for every place of every map. The mean gives one number for each map, for any number of places.

</details>

<details>
<summary>Why is there no ReLU after the last layer?</summary>

It would cut off everything that speaks against a class. The scores go into a softmax, which can use negative numbers.

</details>
