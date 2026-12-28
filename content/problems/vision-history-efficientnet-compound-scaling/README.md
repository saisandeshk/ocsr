---
name: vision-history-efficientnet-compound-scaling
title: Deeper, wider, sharper, all at once (compound scaling, EfficientNet)
tags: [deep-learning, computer-vision, efficiency]
difficulty: Intermediate
---

## Statement

You have a good small network and are allowed ten times the work. What do you make larger? More layers, more maps in each layer, or more pixels in the picture? Each of them helps less and less if it is the only one. EfficientNet enlarges all three together, and one number $\varphi$ says by how much.

The three factors are $d = \alpha^\varphi$ for the depth, $w = \beta^\varphi$ for the width and $r = \gamma^\varphi$ for the resolution. A network here is a list of stages `(layers, channels, reduction)`: so many layers with so many maps each, on maps that are smaller than the picture by the factor `reduction`. Write three functions:

- `compound_scale(phi, alpha=1.2, beta=1.1, gamma=1.15)` returns the triple $(d, w, r)$.
- `scale_network(stages, side, phi)` returns the pair of the new stages and the new side of the picture. The number of layers becomes $\lceil d \cdot \text{layers} \rceil$. The number of maps becomes the multiple of 8 that is nearest to $w \cdot \text{channels}$, and at least 8. Halfway between two, take the larger. The side is $r \cdot \text{side}$, rounded to a whole number.
- `work(stages, side)` returns the multiplications of all layers, if each is a convolution of 3 by 3 with as many maps going in as coming out:

$$\sum_\text{stages} \text{layers} \cdot 9 \cdot \text{channels}^2 \cdot \left(\frac{\text{side}}{\text{reduction}}\right)^2$$

### Example

```python
base = [(1, 16, 2), (2, 24, 4), (2, 40, 8), (3, 80, 16), (3, 112, 16), (4, 192, 32)]
for phi in range(5):
    stages, side = scale_network(base, 224, phi)
    times = work(stages, side) / work(base, 224)
    print(f"phi {phi}: side {side}, {sum(s[0] for s in stages)} layers,",
          f"last {stages[-1]}, work x {times:.1f}")
print("without rounding, for each step: x", round(1.2 * 1.1**2 * 1.15**2, 2))
```

```text output
phi 0: side 224, 15 layers, last (4, 192, 32), work x 1.0
phi 1: side 258, 21 layers, last (5, 208, 32), work x 2.2
phi 2: side 296, 24 layers, last (6, 232, 32), work x 4.1
phi 3: side 341, 29 layers, last (7, 256, 32), work x 8.3
phi 4: side 392, 36 layers, last (9, 280, 32), work x 15.4
without rounding, for each step: x 1.92
```

### Rules

- `phi` can be a fraction, and with 0 nothing changes for channels that are multiples of 8.
- Layers, maps and the side of the picture are whole numbers. `work` returns a float.
- `reduction` stays as it is. `stages` is not changed.

### Hints

<details>
<summary>Hint 1: the nearest multiple of 8</summary>

`int(x / 8 + 0.5) * 8` rounds halves up. Python's `round` would take the even neighbor.

</details>

<details>
<summary>Hint 2: rounding up what is exact</summary>

$1.2^\varphi$ is a float, and $1.2^0 \cdot 3$ is exactly 3. For $\varphi = 0$, `math.ceil` leaves the number of layers as it is.

</details>

## Theory

### Why the work grows by two with each step

The work is a sum of $\text{layers} \cdot \text{channels}^2 \cdot \text{side}^2$. Twice as many layers do twice the work. Twice as many maps do four times the work, since every new map reads from every old one. Twice the side has four times the pixels. So the work grows by

$$d \cdot w^2 \cdot r^2 = \left(\alpha\, \beta^2\, \gamma^2\right)^\varphi$$

The authors asked for $\alpha\, \beta^2\, \gamma^2 \approx 2$, so that each step of $\varphi$ about doubles the work. Among all triples that fulfil this, they tried which one gives the best small network, and found 1.2, 1.1 and 1.15. Their product is 1.92. Then these three stay fixed, and only $\varphi$ grows. The search is done once, on a small network, where it is cheap.

## Explanation

Why should the three belong together? A sharper picture shows finer details. To use them, more maps are needed to describe them, and more layers so that a pixel at the end still sees a large part of the picture. A network that is only deeper has nothing new to look at. In the experiments of the paper, each of the three alone stopped helping at a certain accuracy, and together they went on.

The rounding looks like a detail, and moves the numbers noticeably. A stage with one layer gets a second one at once, however small the factor is. The multiples of 8 are there because hardware computes with 8, 16 or 32 numbers side by side, and 41 maps can take as long as 48.

The published networks B1 to B7 do not follow the formula exactly. Their factors were set by hand near these values. And later work criticized the count itself. [Multiplications are not time](research-vgg-conv-macs): these networks have few of them, but many maps to load and store, and run slower than the numbers promise. EfficientNetV2 was therefore built by measuring the time.

## Afterwards

<details>
<summary>Why does the width enter the work with a square, and the depth without?</summary>

A layer connects every map that comes in with every map that goes out, so its work is proportional to the product of both numbers. Layers are done one after the other, so their number counts once.

</details>

<details>
<summary>How is the work divided if all three factors are chosen together?</summary>

One asks for $\alpha \beta^2 \gamma^2 \approx 2$. Then each step of $\varphi$ doubles the work, whatever part each factor has in it.

</details>

<details>
<summary>Why are the numbers of maps multiples of 8?</summary>

Processors compute several numbers at once, in groups of 8, 16 or more. Numbers in between leave places empty, and cost as much as the next multiple.

</details>
