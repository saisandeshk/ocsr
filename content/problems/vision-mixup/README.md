---
name: vision-mixup
title: Half a cat, half a dog
tags: [deep-learning, computer-vision, augmentation]
difficulty: Beginner
---

## Statement

A network that has seen its training images often enough is 100% sure of each of them, and also of images that it has never seen, where it is wrong. *Mixup* makes it more modest with a strange picture: 70% of a cat laid over 30% of a dog. The right answer for it is also 70% cat and 30% dog.

Write two functions.

`sample_lambda(alpha, rng)` draws the share $\lambda$ of the first image, with one call `rng.beta(alpha, alpha)`, and returns it as a `float`.

`mixup(x1, y1, x2, y2, lam)` mixes two images and their labels:

$$x = \lambda x_1 + (1 - \lambda)\, x_2, \qquad y = \lambda y_1 + (1 - \lambda)\, y_2$$

The images have any shape, the same for both. The labels are one-hot rows: 1 for the right class, 0 for the others. Return the pair `(x, y)`.

### Example

```python
cat, dog = np.full((2, 2), 200.0), np.full((2, 2), 100.0)
x, y = mixup(cat, np.array([1.0, 0.0]), dog, np.array([0.0, 1.0]), lam=0.7)
print(x, y)

rng = np.random.default_rng(0)
for alpha in (0.2, 1.0, 8.0):
    print(alpha, [round(sample_lambda(alpha, rng), 2) for _ in range(6)])
```

```text output
[[170. 170.]
 [170. 170.]] [0.7 0.3]
0.2 [0.99, 0.99, 0.36, 0.28, 0.06, 1.0]
1.0 [0.96, 0.81, 0.41, 0.19, 0.62, 0.16]
8.0 [0.58, 0.68, 0.59, 0.47, 0.53, 0.34]
```

### Rules

- Images are often stored in 8 bits, from 0 to 255. The mixture must be right for them too.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: what happens to 8 bits?</summary>

`0.7 * image` is a float array, also for an image of whole numbers. Is there a step in your formula in which two 8-bit arrays are added or subtracted directly?

</details>

## Theory

### What it teaches the network

Without mixing, the network is only told what is right *at* the training images. What it says between them is left to it, and it tends to jump from "certainly a cat" to "certainly a dog" at some arbitrary place. Mixup shows it points on the line between two images, and asks for an answer that changes evenly from one to the other. The predictions become smoother, and the [certainty](evaluation-calibration) fits better.

It also makes wrong labels less harmful, since hardly any image is ever shown alone.

### What alpha does

The Beta distribution with two equal numbers is symmetric around one half. For $\alpha = 1$ every share is equally likely. For a small $\alpha$, such as 0.2, most shares lie near 0 or 1: one image with a breath of another. For a large one, nearly all lie around one half. For images, 0.2 to 0.4 is usual. Too much mixing makes the task so hard that the network does not even learn the training data.

## Explanation

`lam * x1 + (1 - lam) * x2` multiplies first, and the products are floats. The form `x2 + lam * (x1 - x2)` is the same in mathematics and wrong for 8 bits: $100 - 200$ is 156 there, because the numbers wrap around at 256.

The loss does not need mixed labels. $\lambda$ times the cross-entropy for the first label plus $(1 - \lambda)$ times the one for the second gives the same number, and works with labels as whole numbers. Programs mostly do this, with a single $\lambda$ for a whole batch, and mix the batch with itself in another order.

## Afterwards

<details>
<summary>What does mixup do with the labels?</summary>

It mixes them with the same shares as the images: 0.7 for one class and 0.3 for the other.

</details>

<details>
<summary>Why is `x2 + lam * (x1 - x2)` wrong for images in 8 bits?</summary>

The difference can be below 0, and 8-bit numbers wrap around there. Multiply by the shares first, which gives floats.

</details>
