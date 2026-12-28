---
name: research-vgg-conv-macs
title: Where the weights are, and where the work is (counting VGG-16)
tags: [deep-learning, computer-vision, efficiency]
difficulty: Beginner
---

## Statement

A network can be too large in two ways: too many weights to store, or too many multiplications to do. These are different questions with different answers, and VGG-16 is the best example. You count both, layer by layer, without building the network.

`layers` is a list of three kinds of tuples: `("conv", C_out, k)`, `("pool",)` and `("linear", n_out)`. The picture has the shape $(C, H, W)$ at the start. Write `count(layers, shape)`. It returns a list with a pair `(weights, multiplications)` for each layer:

- A convolution has $C_\text{out}$ filters of $C_\text{in} \cdot k \cdot k$ weights and one bias for each filter. It keeps $H$ and $W$, so every filter is applied at $H \cdot W$ places, and each time every one of its weights is one multiplication. A bias is no multiplication.
- A pooling layer halves $H$ and $W$, rounded down. It has no weights, and counts as 0 multiplications.
- A linear layer first takes all numbers that come in as one long list of $n_\text{in}$. It has $n_\text{in} \cdot n_\text{out}$ weights and $n_\text{out}$ biases, and does one multiplication for each weight.

### Example

`VGG16` is the list of the 13 convolutions, 5 pooling layers and 3 linear layers. The network is shown in three parts.

```python
counts = np.array(count(VGG16, (3, 224, 224)))
total = counts.sum(axis=0)
print("in all:", *(f"{n:,}" for n in total))
print("first 4 convolutions:   ", (counts[:5].sum(axis=0) / total).round(3))
print("the other convolutions: ", (counts[5:18].sum(axis=0) / total).round(3))
print("3 linear layers:        ", (counts[18:].sum(axis=0) / total).round(3))
```

```text output
in all: 138,357,544 15,470,264,320
first 4 convolutions:    [0.002 0.305]
the other convolutions:  [0.104 0.687]
3 linear layers:         [0.894 0.008]
```

Each row shows the share of the weights and the share of the work.

### Rules

- All results are whole numbers.
- `layers` can begin with a linear layer, and it can be empty.

### Hints

<details>
<summary>Hint 1: carry the shape along</summary>

Keep $(C, H, W)$ in variables and update them after each layer. After a linear layer, the shape is `(n_out, 1, 1)`.

</details>

<details>
<summary>Hint 2: from weights to multiplications</summary>

For a convolution, the multiplications are the weights without the biases, times $H \cdot W$. For a linear layer, it is the same with $H \cdot W = 1$.

</details>

## Explanation

Three quarters of all weights are in one place, the first linear layer: it connects $512 \cdot 7 \cdot 7 = 25{,}088$ numbers with 4,096, and that takes 102,764,544 weights. Yet each of them is used once. A weight of the first convolution is used at 50,176 places, so the first four layers with 0.2% of the weights do 30% of the work.

This says where to cut. To make the file smaller, get rid of the linear layers. [A mean over each map](vision-network-in-network) does it, and nearly all networks since then end that way. To make the network faster, make the pictures small early, or the convolutions cheaper. ResNet does both, and with [50 layers](research-resnet-depth-count) it needs about a quarter of the multiplications of VGG-16.

The number of multiplications is called MACs, for "multiply-accumulate", and often FLOPs. Some count the addition as an operation of its own, and their FLOPs are twice as many. It is also not the time that a network takes. Loading numbers from memory can take longer than multiplying them, and a layer with few multiplications can be slow. But the count needs no machine, and it is the same for everybody.

## Afterwards

<details>
<summary>Why does a convolution have few weights and much work?</summary>

Its weights are used again at every place of the map. The work is the number of weights times the number of places.

</details>

<details>
<summary>What happens to weights and work if the picture is twice as high and wide?</summary>

The convolutions keep their weights and do four times the work. The first linear layer gets about four times as many weights, and the trained ones no longer fit.

</details>

<details>
<summary>Which part of VGG-16 would you change to make the file much smaller?</summary>

The first linear layer. It alone has 102.8 of the 138.4 million weights.

</details>
