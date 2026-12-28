---
name: vision-content-style-loss
title: What is in a picture, and what it looks like (style transfer)
tags: [computer-vision, generative-models, gradients]
difficulty: Advanced
---

## Statement

Paint this photo in the manner of that painting. In 2015, Gatys, Ecker and Bethge found that a network trained to recognize objects can do it, without any training for the task. Its feature maps say *what is where*. If one throws the "where" away, what remains is the style. Then the pixels are changed step by step until the content fits the photo and the style fits the painting.

`F` holds the maps of one layer, $(C, H, W)$, and $n = C \cdot H \cdot W$. Write three functions:

- `gram_matrix(F)` returns how strongly each two maps are active at the same places, $(C, C)$:

$$G_{ab} = \frac{1}{n} \sum_{i, j} F_{a, i, j}\, F_{b, i, j}$$

- `content_loss(F, goal)` returns the pair of the mean of $(F - \text{goal})^2$ over all $n$ numbers, a `float`, and its gradient with respect to `F`, $(C, H, W)$. `goal` has the same shape.
- `style_loss(F, goal)` returns the pair of the mean of $(G_{ab} - S_{ab})^2$ over all $C^2$ pairs, a `float`, and its gradient with respect to `F`, $(C, H, W)$. $S$ is the Gram matrix of `goal`, which has as many maps but can have another height and width.

### Example

Three maps with 5 by 5 places. First, the places are shuffled. Then noise is changed along the gradient of the style loss alone, until the style fits.

```python
rng = np.random.default_rng(0)
painting = rng.normal(size=(3, 5, 5)) + np.array([[[1.0]], [[0.0]], [[-1.0]]])
shuffled = painting.reshape(3, 25)[:, rng.permutation(25)].reshape(3, 5, 5)
print(f"shuffled: content {content_loss(shuffled, painting)[0]:.2f},",
      f"style {style_loss(shuffled, painting)[0]:.2f}")
F = rng.normal(size=(3, 5, 5))
for step in range(101):
    loss, grad = style_loss(F, painting)
    if step in (0, 5, 20, 100):
        content = content_loss(F, painting)[0]
        print(f"step {step}: style {loss:.6f}, content {content:.2f}")
    F = F - 40 * grad
```

```text output
shuffled: content 1.78, style 0.00
step 0: style 0.051038, content 2.65
step 5: style 0.005912, content 2.99
step 20: style 0.000006, content 3.15
step 100: style 0.000000, content 3.14
```

### Rules

- The gradient is that of the mean, so nothing is left out: no factor and no sum.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a map as a row</summary>

With `M = F.reshape(C, -1)`, all sums over the places are one matrix product, `M @ M.T`.

</details>

<details>
<summary>Hint 2: the gradient of the style loss</summary>

Go back in two steps. With respect to $G$ it is $\frac{2}{C^2} (G - S)$. For $G = \frac{1}{n} M M^T$ and a symmetric gradient $D$ with respect to $G$, the gradient with respect to $M$ is $\frac{2}{n} D M$, because $M$ appears twice.

</details>

## Theory

### Why the Gram matrix knows no places

Put the $C$ numbers of each place into a column $m_p$. Then $G = \frac{1}{n} \sum_p m_p m_p^T$, one term for each place. A sum does not care about the order of its terms. So any shuffling of the places gives the same matrix. What it does keep: how often the map for "yellow" is active where the map for "swirl" is, and how strong each map is on the whole. That is a fair description of a texture.

It is not a complete one. $G$ has $C^2$ numbers and the maps have $n$. In general, many different maps have the same Gram matrix, and the descent ends at one of them, depending on where it starts.

## Explanation

The second part of the example shows what "style alone" means. The style loss goes to 0, while the maps stay as far from the painting as before. On real pictures, one gets a new texture with the same colors and strokes, and nothing that one could recognize.

The full method adds both losses, each with a weight. The content is compared at one deep layer, where the exact pixels no longer matter. The style is compared at several layers, from fine strokes to larger forms. Then the gradients go back through the network to the pixels. The weights of the network stay as they are, and only the picture changes. Often one adds a term against [noise from pixel to pixel](vision-total-variation).

This takes hundreds of steps for each picture. Later methods trained a network to do it in one pass. They found that even less than the Gram matrix is enough: if one gives each map the [mean and the spread](dl-training-instance-norm) that it has in the painting, the style comes along.

## Afterwards

<details>
<summary>What does the Gram matrix leave out, and what does it keep?</summary>

It leaves out where something is. It keeps which features appear together, and how strongly.

</details>

<details>
<summary>What is changed while a picture is painted in this way?</summary>

The pixels of the picture. The network only measures and is not trained.

</details>

<details>
<summary>Why can the painting have another size than the photo?</summary>

The Gram matrix has one row and one column for each map, whatever the height and the width are. Dividing by the number of values makes the sizes comparable.

</details>
