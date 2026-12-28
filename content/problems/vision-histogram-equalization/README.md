---
name: vision-histogram-equalization
title: Spread the brightness over the whole scale (histogram equalization)
tags: [computer-vision, image-processing, statistics]
difficulty: Beginner
---

## Statement

A photo in fog uses a small part of the scale from black to white, and the eye sees little in it. *Histogram equalization* gives every brightness a new one, so that the pixels spread over the whole scale. The new value depends only on the *rank*: how many pixels are as dark as this one or darker?

Write `equalize_histogram(img)` for a gray picture, $(H, W)$, with whole numbers from 0 to 255 of the type `uint8`. Let $c(v)$ be the number of pixels with a value of at most $v$, let $c_0$ be the number of pixels that have the smallest value in the picture, and let $n = H \cdot W$. Every pixel with the value $v$ gets the new value

$$T(v) = \text{round}\!\left(255 \cdot \frac{c(v) - c_0}{n - c_0}\right)$$

The result is $(H, W)$ with the type `uint8`.

### Example

First, a tiny foggy picture. Then a dark one, with the share of its pixels in each quarter of the scale.

```python
fog = np.array([[120, 120, 121, 122], [120, 121, 122, 124], [121, 122, 124, 130]])
print(equalize_histogram(fog.astype(np.uint8)))
values = np.random.default_rng(0).beta(1.2, 8, size=(100, 100)) * 255
night = values.astype(np.uint8)
for name, img in (("before", night), ("after", equalize_histogram(night))):
    share = np.bincount(img.ravel() // 64, minlength=4) / img.size
    print(f"{name}: {share.round(2)}, {len(np.unique(img))} different values")
```

```text output
[[  0   0  85 170]
 [  0  85 170 227]
 [ 85 170 227 255]]
before: [0.86 0.13 0.01 0.  ], 158 different values
after: [0.25 0.24 0.26 0.25], 97 different values
```

### Rules

- The smallest value of the picture becomes 0 and the largest 255.
- If all pixels have the same value, the picture comes back unchanged.
- Round with `np.round`. A picture of 2,000 by 2,000 pixels takes less than a second.
- `img` is not changed.

### Hints

<details>
<summary>Hint 1: counting</summary>

`np.bincount(img.ravel(), minlength=256)` counts how often each value occurs. `np.cumsum` turns this into $c(v)$ for all 256 values at once.

</details>

<details>
<summary>Hint 2: a table in place of a loop</summary>

Compute $T$ for all 256 values, as an array `table`. Then `table[img]` looks up all pixels in one go.

</details>

## Theory

### Why ranks are spread evenly

Forget the rounding for a moment, and let all values be different. Sort the $n$ pixels. The darkest has rank 1, the next one 2, and so on, and each rank occurs once. So the ranks divided by $n$ are spread evenly between 0 and 1, whatever the values were. That is all the method uses.

In terms of probability: let $F(v)$ be the share of the pixels with a value of at most $v$. Then the share of pixels with $F(\text{value}) \leq u$ is $u$. A random number that is put into its own distribution function becomes uniform.

In a real picture, many pixels share a value, and they must stay together. So the new histogram is not flat. It has the same bars as before, at other places: far apart where the bars are high, and close together where they are low.

## Explanation

Look at how much two neighboring values $v - 1$ and $v$ move apart. It is $255 \cdot h(v) / (n - c_0)$, where $h(v)$ is the number of pixels with the value $v$. So contrast goes to where many pixels are, and it is taken from where few are. In the foggy picture, the step from 120 to 121 becomes one of 85.

This explains the weak side too. A large, even area, such as the night sky, has many pixels with almost the same value. The method takes their small differences, which are noise, and makes them large. Also, a picture that was meant to be dark is dark no longer. And no detail comes back that was lost: the number of different values never grows. It can shrink, if two rare values are rounded to the same one.

A common improvement cuts the picture into tiles, makes a table for each, limits how steep it may be, and blends the tables of neighboring tiles. It is known as CLAHE and is often used for medical pictures.

For color, do not treat red, green and blue one by one. Each would get another table, and the colors would shift. Change the [brightness](vision-grayscale-channel-normalization) and keep the color.

## Afterwards

<details>
<summary>What happens if you apply it a second time?</summary>

Nothing, or almost nothing. The table depends only on ranks, and the first pass has kept them. A small change is possible where rounding has put two values together.

</details>

<details>
<summary>Can two pixels swap their order, so that the darker one becomes the brighter one?</summary>

No. The number of pixels with at most a given value never falls when the value grows. They can become equal.

</details>

<details>
<summary>Why does it make the noise in an even area stronger?</summary>

Many pixels with nearly the same value make high bars, and high bars are moved far apart. So the small differences between them become large.

</details>
