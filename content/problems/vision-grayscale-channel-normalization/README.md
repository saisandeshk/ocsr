---
name: vision-grayscale-channel-normalization
title: Gray as the eye sees it, and channels on one scale
tags: [computer-vision, image-processing, preprocessing]
difficulty: Beginner
---

## Statement

Two small steps stand before almost every network for pictures. One makes a gray picture out of a colored one, for tasks in which color does not matter. The other brings red, green and blue to mean 0 and spread 1, with numbers that come from the training pictures.

A picture is $(H, W, 3)$, with red, green and blue at the end. Its values can be whole numbers from 0 to 255 of the type `uint8`, as in a file. Write three functions:

- `to_grayscale(img)` returns the brightness of each pixel, $(H, W)$: $0.299\, R + 0.587\, G + 0.114\, B$.
- `channel_stats(images)` takes a list of pictures, which can have different sizes. It returns the pair of the mean and the standard deviation of each color, both $(3,)$, over all pixels of all pictures together. Look at one picture after the other, and do not join them into one array: a real collection does not fit into memory.
- `normalize_channels(img, mean, std)` subtracts the mean of each color and divides by its standard deviation, $(H, W, 3)$.

### Example

```python
colors = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [200, 200, 200]]
colors = np.array([colors], np.uint8)
print("red, green, blue, gray:", to_grayscale(colors).round(1))
rng = np.random.default_rng(0)
night = rng.integers(0, 40, size=(20, 30, 3), dtype=np.uint8)
day = rng.integers(150, 250, size=(40, 30, 3), dtype=np.uint8)
mean, std = channel_stats([night, day])
print("mean", mean.round(1), "std", std.round(1))
alone = [img.std(axis=(0, 1)) for img in (night, day)]
print("mean of both stds:", np.mean(alone, axis=0).round(1))
night = normalize_channels(night, mean, std)
print("night, normalized:", night.mean(axis=(0, 1)).round(2))
```

```text output
red, green, blue, gray: [[ 76.2 149.7  29.1 200. ]]
mean [139.9 140.  138.8] std [88.1 89.  88.7]
mean of both stds: [20.1 20.2 20.2]
night, normalized: [-1.36 -1.36 -1.36]
```

### Rules

- The standard deviation is the root of the mean squared distance from the mean, divided by the number of pixels and not by one less.
- Every pixel counts the same, so a larger picture counts more.
- The results hold floats, whatever type the picture has.
- No color is the same in all pixels. The pictures are not changed.

### Hints

<details>
<summary>Hint 1: three sums are enough</summary>

The variance is the mean of the squares minus the square of the mean. So keep, for each color, the number of pixels, the sum of the values, and the sum of their squares.

</details>

<details>
<summary>Hint 2: whole numbers that run over</summary>

In `uint8`, $20^2$ is 144, because 400 does not fit, and NumPy says nothing. Turn the picture into floats first.

</details>

## Explanation

Why these three weights? The eye reacts most strongly to green and least to blue. With equal weights, a pure blue would become as bright as a pure green, and nobody sees it that way. The weights add up to 1, so a gray pixel keeps its value.

The second output shows a common mistake. The night is dark everywhere and the day bright everywhere, so within each picture the values differ little. The large difference is the one *between* the pictures, and the mean of the two standard deviations does not know it. Only sums over all pixels do.

After normalizing, the dark picture has negative values, and is still dark compared with the others. That is intended. If one normalized each picture with its own mean, day and night would look alike, and the information would be gone.

The numbers must come from the training pictures and be stored with the model. The numbers that one finds everywhere, `[0.485, 0.456, 0.406]` and `[0.229, 0.224, 0.225]`, are the mean and the spread of ImageNet for values from 0 to 1. A model that was trained with them needs them for every new picture, whatever the new collection looks like. Two mistakes are frequent and silent: forgetting to divide by 255 first, and mixing up red and blue, because some libraries load pictures as blue, green, red.

## Afterwards

<details>
<summary>Why does green count most in the brightness?</summary>

The eye is most sensitive to it. A pure green looks much brighter than a pure blue of the same strength.

</details>

<details>
<summary>Why is the mean of the standard deviations of all pictures not the right number?</summary>

It only knows how much the values differ within each picture. Differences between pictures, such as dark and bright ones, are missing.

</details>

<details>
<summary>A model was trained with the numbers of ImageNet and is now used for X-ray pictures. Which mean do you subtract?</summary>

The one that it was trained with. The model has learned what values mean on that scale.

</details>
