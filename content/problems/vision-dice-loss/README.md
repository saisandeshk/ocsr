---
name: vision-dice-loss
title: A small object in a large picture (Dice loss)
tags: [computer-vision, segmentation, loss-functions, gradients]
difficulty: Intermediate
---

## Statement

A tumor covers nine pixels of a scan with thousands. A network that marks nothing at all is right for more than 99% of the pixels, and useless. The *Dice coefficient* does not count what is right. It asks how well two areas overlap: twice the common part, divided by the sum of both sizes. It is 1 for a perfect match and 0 if they do not touch.

`pred`, $(N, H, W)$, holds a probability for each pixel of $N$ pictures, and `target`, the same shape, holds 0 or 1. For one picture, with sums over its pixels,

$$D = \frac{2 \sum_i p_i t_i + \varepsilon}{\sum_i p_i + \sum_i t_i + \varepsilon}$$

Write three functions:

- `dice_coefficient(pred, target, eps=1e-6)` returns $D$ for each picture, $(N,)$.
- `dice_loss(pred, target, eps=1e-6)` returns 1 minus the mean of these $N$ numbers, a `float`.
- `dice_loss_grad(pred, target, eps=1e-6)` returns the gradient of the loss with respect to `pred`, $(N, H, W)$.

### Example

An object of nine pixels. Three predictions are judged by the share of correct pixels and by the Dice coefficient. Then a network that says 0.1 everywhere is pulled by two losses.

```python
target = np.zeros((1, 20, 20))
target[0, 8:11, 8:11] = 1
nothing, wide = np.zeros((1, 20, 20)), np.zeros((1, 20, 20))
wide[0, 7:12, 7:12] = 1
for name, pred in (("nothing", nothing), ("too wide", wide), ("exact", target)):
    right, dice = (pred == target).mean(), dice_coefficient(pred, target)[0]
    print(f"{name:8}  correct pixels {right:.3f}  Dice {dice:.3f}")
p, t = np.full((1, 20, 20), 0.1), target
for name, grad in (("cross-entropy", (p - t) / (p * (1 - p)) / 400),
                   ("Dice", dice_loss_grad(p, t))):
    print(f"{name}: object pulls {-grad[t == 1].sum():.3f} up,",
          f"background {grad[t == 0].sum():.3f} down")
```

```text output
nothing   correct pixels 0.978  Dice 0.000
too wide  correct pixels 0.960  Dice 0.529
exact     correct pixels 1.000  Dice 1.000
cross-entropy: object pulls 0.225 up, background 1.086 down
Dice: object pulls 0.361 up, background 0.293 down
```

### Rules

- `eps` is in the numerator and in the denominator. So a picture without an object and an empty prediction gives 1.
- The mean is over the pictures. The pixels of different pictures are not joined.
- `pred` can also be $(N, K)$ or have more axes. The first axis counts the pictures.

### Hints

<details>
<summary>Hint 1: sums over a picture</summary>

`pred.reshape(len(pred), -1)` has one row for each picture, whatever its shape was.

</details>

<details>
<summary>Hint 2: the gradient of a quotient</summary>

Write $D = A / B$. A pixel $p_i$ appears in $A$ with the factor $2 t_i$ and in $B$ with the factor 1. So $\frac{\partial D}{\partial p_i} = \frac{2 t_i}{B} - \frac{A}{B^2}$. The loss has a minus and a mean over $N$.

</details>

## Theory

### Who pulls harder

Let an object have $m$ of the $n$ pixels, and let the prediction be $q$ everywhere. Leave out $\varepsilon$. Then $A = 2qm$ and $B = qn + m$. From the gradient above, each object pixel pulls up with $\frac{2}{B} - \frac{A}{B^2} = \frac{2B - A}{B^2}$, and each background pixel pulls down with $\frac{A}{B^2}$. Add up both sides:

$$\text{object: } \frac{m\,(2qn + 2m - 2qm)}{B^2} \qquad \text{background: } \frac{(n - m)\, 2qm}{B^2}$$

The quotient of the two is $1 + \frac{m}{q (n - m)}$. It is larger than 1 for every size of the object. So the nine pixels together always pull harder than all the background, and the network cannot rest at "nothing".

With cross-entropy, the pulls are $\frac{m}{q}$ and $\frac{n - m}{1 - q}$, both divided by $n$. They are equal at $q = \frac{m}{n}$. A network that has not learned anything about the object yet comes to rest at a tiny probability everywhere.

## Explanation

The first table shows that "too wide" has fewer correct pixels than "nothing", but a doctor would prefer it. The Dice coefficient agrees with the doctor. It never looks at the background that both sides leave out. Ten times more empty tissue around the object does not change it.

The mean over pictures has a purpose too. In one common sum, a picture with a large object would decide everything. With one number for each picture, a small object counts as much as a large one.

Dice has weak sides. The gradient of each pixel depends on all the others, and with small objects it jumps from step to step. A single wrong pixel costs a lot if the object has only three. The probabilities also tend to go to 0 or 1, so they say little about how sure the network is. Many people therefore add Dice and cross-entropy.

For masks of 0 and 1, Dice is closely related to the [intersection over union](vision-mean-iou): with $J = \frac{TP}{TP + FP + FN}$ one has $D = \frac{2J}{1 + J}$. Both put two predictions for one picture into the same order.

## Afterwards

<details>
<summary>Why is the share of correct pixels a bad measure for small objects?</summary>

Almost all pixels are background. A prediction that marks nothing is right for nearly all of them.

</details>

<details>
<summary>A picture has no object, and the predictions add up to 10. What is D, and what does the gradient do with a tiny eps?</summary>

$D = \frac{\varepsilon}{10 + \varepsilon}$, almost 0. The gradient is $\frac{\varepsilon}{(10 + \varepsilon)^2}$ for each pixel, almost 0 too. So the loss is as bad as it can be, and nothing pulls the predictions down. With an `eps` of about 1, or with cross-entropy added, there is a pull.

</details>

<details>
<summary>What is the Dice coefficient if the IoU is one half?</summary>

$\frac{2 \cdot 0.5}{1.5} = \frac{2}{3}$. Dice is never the smaller one of the two.

</details>
