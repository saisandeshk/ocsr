---
name: dl-training-data-augmentation
title: A new version of every image, every time
tags: [deep-learning, regularization, images]
difficulty: Intermediate
---

## Statement

A cat that is mirrored or stands a few pixels further left is still a cat. If you show the network a slightly different version in every epoch, it cannot learn the pixels by heart. This costs nothing but a few random numbers, and those are where the mistakes are made.

An image is an array of shape `(height, width, channels)`. Write three functions.

**Mirror.** `horizontal_flip(image)` exchanges left and right.

**Crop.** `random_crop(image, crop_h, crop_w, rng)` returns a window of shape `(crop_h, crop_w, channels)`. All places where the window fits into the image are equally likely.

**Both, for a batch.** `augment(images, pad, rng)` takes `(N, height, width, channels)` and returns the same shape. Each image is surrounded by `pad` rows and columns of zeros, cropped back to its old size at a random place, and then mirrored with probability 1/2.

```text
pad = 1            a random crop of the old size
0 0 0 0 0
0 a b c 0          0 0 0        and in half of
0 d e f 0    ──▶   a b c        the cases       0 0 0
0 0 0 0 0                       mirrored        c b a
```

### Example

One image with a single channel, mirrored, and then four random versions of it. The first is shifted, the third is shifted and mirrored.

```python
image = np.arange(1, 7).reshape(2, 3, 1)
print(horizontal_flip(image)[..., 0])
batch = np.stack([image] * 4)
for version in augment(batch, pad=1, rng=np.random.default_rng(5)):
    print(version[..., 0].tolist())
```

```text output
[[3 2 1]
 [6 5 4]]
[[5, 6, 0], [0, 0, 0]]
[[3, 2, 1], [6, 5, 4]]
[[5, 4, 0], [0, 0, 0]]
[[3, 2, 1], [6, 5, 4]]
```

### Rules

- `rng` is a NumPy generator, and all random numbers come from it.
- Every image of the batch gets random numbers of its own.
- `horizontal_flip` and `random_crop` also work for images without a channel axis, `(height, width)`.
- The type of the numbers stays the same, and nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which axis is left and right</summary>

In `(height, width, channels)`, going along axis 0 means going down. Along which axis do you walk from left to right? A slice with step -1 walks it backward.

</details>

<details>
<summary>Hint 2: how many places</summary>

An image is 5 wide and the window 3. At which columns can the window begin? Count them, and compare with what `rng.integers(0, high)` returns: is `high` one of the results?

</details>

<details>
<summary>Hint 3: a batch</summary>

Put the images one after the other through the two functions, and build a new array with `np.stack`. `np.pad` takes a pair of widths for each axis. What is the pair for the channels?

</details>

## Explanation

A window of width 3 fits into a width of 5 at the columns 0, 1 and 2, which are `width - crop_w + 1` places. `rng.integers` never returns its upper limit, so that number is the limit. Without the `+ 1`, the last place is never drawn. Worse, a window as large as the image leaves no place at all, and `integers` raises an error.

Drawing one place and one coin for the whole batch is the mistake that is hardest to notice. The images look right, but a batch then holds a single variation and not `N`.

The order of the two steps does not matter here, because every place is as likely as its mirror image. The label matters: a mirrored cat is a cat, while a mirrored "b" is a "d". Choose changes that leave the answer alone.

This recipe with a padding of 4 is the standard for CIFAR-10. In `torchvision` it is `RandomCrop(32, padding=4)` and `RandomHorizontalFlip()`. Validation images go through none of it.

## Afterwards

<details>
<summary>At how many places does a window of width `w` fit into a width of `W`?</summary>

At `W - w + 1`. With `rng.integers(0, W - w + 1)` each is equally likely, because the upper limit is excluded.

</details>

<details>
<summary>When is mirroring an image a bad idea?</summary>

When it changes the answer: for letters and digits, for road signs with an arrow, for left and right in a medical image.

</details>

<details>
<summary>Are validation images augmented too?</summary>

No. You want to measure the model on the data as it is, and get the same number each time.

</details>
