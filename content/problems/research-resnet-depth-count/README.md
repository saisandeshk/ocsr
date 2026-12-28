---
name: research-resnet-depth-count
title: Sixteen more layers for hardly more work (the bottleneck of ResNet-50)
tags: [deep-learning, computer-vision, efficiency]
difficulty: Intermediate
---

## Statement

ResNet comes in sizes such as 18, 34 and 50. From 34 to 50 there are sixteen more layers, but hardly more work. The trick is another block. You write down the plan of these networks and count.

All of them have the same skeleton. First a convolution of 7 by 7 from 3 to 64 maps. Then four stages of blocks with the widths $w = 64, 128, 256, 512$. At the end, the mean of each map and one linear layer. `blocks` says how many blocks each stage has. There are two kinds:

- *Basic*: two convolutions of 3 by 3, from $c$ to $w$ and from $w$ to $w$ maps.
- *Bottleneck*: 1 by 1 from $c$ to $w$, 3 by 3 from $w$ to $w$, and 1 by 1 from $w$ to $4w$.

Here $c$ is the number of maps that come in. Around each block runs a shortcut that adds the input to the output. If the block changes the number of maps, the shortcut needs a convolution of 1 by 1 to do the same.

Write three functions:

- `convolutions(blocks, bottleneck)` returns the list of all convolutions as tuples `(k, c_in, c_out)`, in this order: the first one, then block after block, in each block its own ones first and then that of the shortcut, if there is one.
- `depth(blocks, bottleneck)` returns the number in the name of the network. It counts the first convolution, those inside of the blocks and the linear layer, but not the shortcuts.
- `weights(blocks, bottleneck, classes=1000)` returns the number of all learned numbers. No convolution has a bias, but each is followed by a batch norm with 2 numbers for each of its maps. The linear layer has a bias.

### Example

```python
plans = [((2, 2, 2, 2), False), ((3, 4, 6, 3), False), ((3, 4, 6, 3), True)]
for plan in plans:
    print(f"ResNet-{depth(*plan)}: {weights(*plan):,} weights")
for number, one in enumerate(convolutions((3, 4, 6, 3), True)[:9]):
    print(number, one)
```

```text output
ResNet-18: 11,689,512 weights
ResNet-34: 21,797,672 weights
ResNet-50: 25,557,032 weights
0 (7, 3, 64)
1 (1, 64, 64)
2 (3, 64, 64)
3 (1, 64, 256)
4 (1, 64, 256)
5 (1, 256, 64)
6 (3, 64, 64)
7 (1, 64, 256)
8 (1, 256, 64)
```

Number 4 is the shortcut around the first block. The second block needs none.

### Rules

- `bottleneck` is `True` or `False` and holds for all blocks.
- A stage can have 0 blocks. Then the maps go on as they are.
- All results are whole numbers.

### Hints

<details>
<summary>Hint 1: one number to carry along</summary>

Keep in a variable how many maps go into the next block. After a block it is $w$ or $4w$.

</details>

<details>
<summary>Hint 2: which blocks need a convolution in the shortcut?</summary>

Those where the number of maps before and after differs. With basic blocks, the first stage has none, because 64 maps go in and come out. With bottlenecks, it has one.

</details>

## Explanation

The two larger networks have the same 16 blocks. What differs is what is in a block. Take the second stage, with 512 maps outside and 128 inside the bottleneck:

$$512 \cdot 128 + 9 \cdot 128 \cdot 128 + 128 \cdot 512 = 278{,}528$$

Two convolutions of 3 by 3 directly on 512 maps would have $2 \cdot 9 \cdot 512^2 = 4{,}718{,}592$ weights. The [convolutions of 1 by 1](vision-modern-pointwise-conv) bring the number of maps down, so that the expensive one works on few, and up again. A basic block with 128 maps has 294,912. So a bottleneck costs about as much, has three layers in place of two, and hands on four times as many maps.

By the numbers in the paper, ResNet-34 needs 3.6 billion multiplications for a picture and ResNet-50 needs 3.8. [VGG-16](research-vgg-conv-macs) needs 15.3 with a third of the layers.

What makes such a depth possible is the shortcut. Without it, networks of more than about 20 layers got worse, even on the data they were trained on. The deeper network could have copied the smaller one and done nothing in the other layers, but training did not find this. With a shortcut, doing nothing is [what a block does if its weights are 0](vision-modern-residual-block).

Depth is a rough measure, by the way. In these counts, a layer is what has weights. Pooling, normalization and the shortcuts are left out.

## Afterwards

<details>
<summary>Why does ResNet-50 have hardly more work than ResNet-34?</summary>

Both have 16 blocks. The bottleneck adds a layer to each block, but does its 3 by 3 convolution on a quarter of the maps, so a block costs about the same.

</details>

<details>
<summary>When does a shortcut need weights of its own?</summary>

When the block changes the number or the size of the maps. Then the input cannot be added to the output directly, and a convolution of 1 by 1 brings it to the same shape.

</details>

<details>
<summary>What is counted in the 50 of ResNet-50?</summary>

One convolution at the start, $3 \cdot 16 = 48$ in the blocks, and one linear layer. The convolutions of the shortcuts are not counted.

</details>
