---
name: research-ldm-compression-ratio
title: Dream in small, paint in large (latent diffusion)
tags: [diffusion, generative-models, compression]
difficulty: Advanced
---

## Statement

A picture of 512 by 512 pixels in three colors has 786,432 numbers. A diffusion network has to look at all of them in every step, and most of them say what their neighbors say anyway. *Latent diffusion*, the idea behind Stable Diffusion, first learns to write pictures in a short form: for each patch of 8 by 8 pixels, 4 numbers in place of 192. The diffusion takes place among the short forms, and only the last one is turned into pixels.

The short form is learned once, before the diffusion. Here the encoder is the best *linear* one: it describes each patch by the $c$ directions in which patches differ most. Write a class `PatchCoder`.

- `PatchCoder(pictures, f, c)` learns from pictures of the shape $(N, H, W, C)$. It cuts them into patches of $f \times f$ pixels without overlap, with $D = f \cdot f \cdot C$ numbers each, and finds their mean and the first $c$ principal directions.
- `encode(pictures)` returns the short form, $(N, H/f, W/f, c)$. In each place stand the $c$ coordinates of the patch along the directions, after the mean was taken away. All of them are divided by *one* number $s$, so that the short forms of the training pictures have the variance 1 as a whole. The [noise](vision-forward-diffusion) that will be mixed in has the variance 1 as well.
- `decode(latents)` goes back to pictures, $(N, H, W, C)$.

Two functions are there: `cut(pictures, f)` gives the patches, $(N, H/f, W/f, D)$, and `join(patches, f)` puts them together again.

### Example

Soft pictures of 32 by 32 pixels in three colors. Of 3,072 numbers, 64 are left, and new pictures come back with an error of a thousandth.

```python
rng = np.random.default_rng(0)
coder = PatchCoder(soft_pictures(200, rng), f=8, c=4)
new = soft_pictures(20, rng)
latents = coder.encode(new)
back = coder.decode(latents)
print(new[0].shape, latents[0].shape, new[0].size // latents[0].size)
print(f"error: {((back - new) ** 2).mean() / new.var():.1%}")
print("spread:", latents.std().round(2), new.std().round(2))
```

```text output
(32, 32, 3) (4, 4, 4) 48
error: 0.1%
spread: 0.93 1.22
```

### Rules

- $H$ and $W$ are multiples of $f$. They may differ, and `encode` also takes pictures of another size than those in the training.
- $c \le D$, and there are at least $c$ patches that differ. The directions are orthogonal and have length 1. Their signs are free.
- The variance is the one of all numbers in the short forms of the training pictures, taken together, divided by their count.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all patches in one table</summary>

For the directions, it does not matter from which picture a patch comes. `cut(pictures, f).reshape(-1, D)` has one row for each patch.

</details>

<details>
<summary>Hint 2: the directions</summary>

`np.linalg.svd(table - mean, full_matrices=False)` returns three things. The rows of the last one are the principal directions, the most important first.

</details>

<details>
<summary>Hint 3: there and back</summary>

With the directions as rows of `B`, $(c, D)$, the coordinates of a patch are `patch @ B.T`. And if you know the coordinates, how do you add up the directions again? What happens with the mean and with $s$, and in which order?

</details>

## Theory

### What it saves

For a factor $f$ and $c$ numbers in each place, the short form has

$$\frac{H \cdot W \cdot 3}{\frac{H}{f} \cdot \frac{W}{f} \cdot c} = \frac{3 f^2}{c}$$

times fewer numbers: 48 for $f = 8$ and $c = 4$. For attention, the places count, and their *pairs*. 64 times fewer places are 4,096 times fewer pairs. Without that, attention over a picture of this size would not be possible at all.

### Why not make it even shorter?

What the short form does not contain, no diffusion brings back. The decoder puts an upper limit on the quality of every picture that the model will ever make. Small faces and letters are the first to suffer: with $f = 8$, a letter of 8 by 8 pixels has to fit into 4 numbers. Newer models use 16 numbers in each place instead of 4, for this very reason.

## Explanation

The number $s$ looks like a detail. Without it, the short forms might have a variance of 30, and the noise of the diffusion one of 1. The schedule would hardly disturb them, and the model would never practice on real noise. In the code of Stable Diffusion this is the number 0.18215 that appears without any explanation: the short forms are multiplied with it, because $1 / 0.18215 \approx 5.5$ was their spread.

One number for all, and not one for each direction: the first directions contain more than the last ones, and the model should see that.

The real encoder is a deep convolutional network, and so is the decoder. It learns with a loss that compares pictures as people see them, and with a [judge](dl-generative-gan) that recognizes blurred ones. A linear coder can store soft patches only: in the example, the four directions are brightness, two slopes and the tint, and there is nothing else in these pictures. The network has learned what hair and leaves look like, and paints them from very little.

## Afterwards

<details>
<summary>Where does the diffusion take place in Stable Diffusion?</summary>

Not among pixels but in a short form, which an autoencoder has learned before. Only the finished short form is turned into a picture.

</details>

<details>
<summary>Patches of 8 by 8 pixels in three colors become 4 numbers. How many times fewer numbers are that, and how many times fewer pairs of places?</summary>

48 times fewer numbers. There are 64 times fewer places, and so 4,096 times fewer pairs for attention.

</details>

<details>
<summary>Why are the short forms divided by their spread?</summary>

The noise schedule is made for data with the variance 1. With larger numbers, the noise would hardly disturb them, and with smaller ones it would cover them at once.

</details>
