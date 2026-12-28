---
name: dl-training-adagrad
title: Rare words get longer steps
tags: [optimization, adaptive-methods, training]
difficulty: Beginner
---

## Statement

In a model of texts, the weight for "the" gets a gradient in every step, and the one for "giraffe" perhaps in every hundredth. With the same learning rate for both, "giraffe" has hardly moved when "the" has long arrived. *Adagrad* gives each weight a rate of its own: the more it has been pushed so far, the smaller its steps become.

For each weight, add up the squares of all gradients so far, and divide by the root of the sum:

$$s \leftarrow s + g^2, \qquad w \leftarrow w - \eta\, \frac{g}{\sqrt{s} + \varepsilon}$$

Write `adagrad_step(w, g, s, lr, eps=1e-8)`. The three arrays have the same shape. Return the pair of the new `w` and the new `s`.

### Example

The first weight gets the gradient 1 in every step, the second one only in every tenth. After 100 steps, plain descent has moved the first one ten times as far. With Adagrad, it is not even four times as far.

```python
w, s, plain = np.zeros(2), np.zeros(2), np.zeros(2)
for step in range(100):
    g = np.array([1.0, 1.0 if step % 10 == 0 else 0.0])
    w, s = adagrad_step(w, g, s, lr=0.1)
    plain = plain - 0.1 * g
print("plain  ", plain.round(2))
print("adagrad", w.round(2), s)
```

```text output
plain   [-10.  -1.]
adagrad [-1.86 -0.5 ] [100.  10.]
```

### Rules

- Every weight has its own sum. The new gradient is added before dividing.
- $\varepsilon$ is added to the root, not to the sum. A weight that has never had a gradient stays where it is, without a warning.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the first step</summary>

At the beginning $s = 0$. How long is the first step for a gradient of 1000, and how long for one of 0.001?

</details>

## Theory

### How far a weight gets

Let a weight get the same gradient $g$ in every step. After $t$ steps $s = t g^2$, so step number $t$ has the length

$$\eta\, \frac{|g|}{\sqrt{t g^2}} = \frac{\eta}{\sqrt{t}}$$

The size of the gradient cancels, and only the number of steps counts. The steps get shorter, but they add up to about $2 \eta \sqrt{T}$ after $T$ steps, which has no limit. So every point can be reached.

A weight that gets a gradient only in every tenth step has moved $2 \eta \sqrt{T / 10}$ in the same time. That is less by a factor of $\sqrt{10} \approx 3.2$, instead of 10.

## Explanation

The method came from advertising and search, where a model has millions of columns that are nearly always 0. There it is still in use. A rare word tells a lot when it appears, and one should listen to it.

The learning rate is easy to choose, since the unit of the gradient plays no part. If you measure a column in millimeters instead of meters, all its gradients change by a factor of 1000, and the steps stay the same.

The weakness is that the sum never shrinks. In a long training of a deep network, the steps become tiny before it has arrived. RMSProp and [Adam](dl-training-adam-full-update) therefore replace the sum by a mean that forgets. Then the rate does not fall by itself, and one needs a [schedule](dl-training-lr-warmup-cosine-decay).

Adagrad looks at each weight on its own. If two weights always move together, it does not notice. For this, one needs [tables instead of a sum for each weight](research-shampoo-accumulate).

## Afterwards

<details>
<summary>What does Adagrad divide the gradient of a weight by?</summary>

By the root of the sum of the squares of all its gradients so far.

</details>

<details>
<summary>Which weights get longer steps in Adagrad than others?</summary>

Those that have rarely had a gradient, or only small ones.

</details>

<details>
<summary>Why is Adagrad seldom used for deep networks?</summary>

Its sum only grows, so the steps become shorter and shorter. RMSProp and Adam use a mean that forgets.

</details>
