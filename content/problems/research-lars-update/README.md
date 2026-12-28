---
name: research-lars-update
title: One rate for layers of very different size (LARS)
tags: [optimization, large-batches, training]
difficulty: Intermediate
---

## Statement

With one learning rate for a whole network, one layer may change by half in a single step while another one hardly moves. In AlexNet, the quotient of the length of the weights and the length of their gradient was 5.76 for the first layer and 1345 for a later one. The learning rate has to be small enough for the first, and is then far too small for the other. With large batches, which need large rates, this is where the training breaks.

*LARS* measures both lengths for each layer, and takes a step that suits the layer. For the weights $w$ of one layer, with the gradient $g$ and the velocity $v$:

$$\lambda = \eta \, \frac{\lVert w \rVert}{\lVert g \rVert + \beta \lVert w \rVert}, \qquad v \leftarrow \mu v + \text{lr} \cdot \lambda \, (g + \beta w), \qquad w \leftarrow w - v$$

Here $\lVert \cdot \rVert$ is the root of the sum of all squares of the layer, $\eta$ is the *trust* in a layer, a small number, $\beta$ the weight decay, and $\mu$ the momentum.

Write `lars_update(w, g, v, lr, eta=0.001, decay=0.0005, momentum=0.9)` for one layer. `w`, `g` and `v` have the same shape, whatever it is. It returns the pair of the new `w` and the new `v`.

### Example

A product of two matrices, one with large weights and one with small ones. First the quotient of the two lengths for each. Then the loss after 200 steps, with three rates that differ by a factor of 100.

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(200, 6))
Y = X @ rng.normal(size=(6, 3))
start = [30 * rng.normal(size=(6, 8)), 0.03 * rng.normal(size=(8, 3))]

def grads(A, B):
    E = 2 * (X @ A @ B - Y) / Y.size
    return [X.T @ E @ B.T, A.T @ X.T @ E]

def plain(w, g, v, lr):
    return w - lr * g, v

def train(step, lr):
    layers, state = start, [np.zeros(w.shape) for w in start]
    for t in range(200):
        rate = lr * (1 - t / 200)
        new = [step(*a, rate) for a in zip(layers, grads(*layers), state)]
        layers, state = zip(*new)
    return np.mean((X @ layers[0] @ layers[1] - Y) ** 2)

for w, g in zip(start, grads(*start)):
    print(f"quotient {np.linalg.norm(w) / np.linalg.norm(g):.4f}")
np.seterr(all="ignore")
for c in (1, 10, 100):
    print(f"plain {train(plain, 1e-5 * c):.1e}   LARS {train(lars_update, c):.1e}")
```

```text output
quotient 336.5201
quotient 0.0002
plain 8.1e-01   LARS 4.1e-03
plain 4.4e-03   LARS 3.1e-06
plain nan   LARS 2.8e-04
```

A plain step that changes the first layer by one percent would change the second one more than ten thousand times over. With the largest rate, plain descent has exploded.

### Rules

- The length is that of the whole array, also for a matrix.
- If `w` or `g` is 0 everywhere, take $\lambda = 1$. Otherwise a layer that starts at 0 would never move.
- New arrays are returned, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two numbers for each layer</summary>

$\lambda$ is a single number for the whole layer. So the direction of the step stays that of $g + \beta w$, and only its length changes.

</details>

<details>
<summary>Hint 2: where the learning rate goes</summary>

It is multiplied into the velocity, and not into the step. What happens to the old velocity if the rate falls?

</details>

## Theory

### How far a layer moves

Leave out momentum and decay. Then the step is $\text{lr} \cdot \eta \, \lVert w \rVert \, g / \lVert g \rVert$. Its length is

$$\text{lr} \cdot \eta \cdot \lVert w \rVert$$

The size of the gradient has dropped out. In each step, every layer changes by the same *share* of its own length. With $\text{lr} = 10$ and $\eta = 0.001$, this is one percent. Whether the weights are around 30 or around 0.03 plays no part any more.

This is also a weakness: near the minimum the gradient gets small, and the step does not. A run with LARS comes to rest only if the learning rate goes to 0, as in the example.

### Why large batches need it

A batch that is 32 times larger has 32 times fewer steps in an epoch. To get equally far, one [raises the learning rate](research-goyal-scaled-lr). At some point, a single layer cannot take it, and the whole network diverges because of this one. LARS holds every layer back in proportion. With it, ResNet-50 was trained with batches of 32,000 pictures.

## Explanation

The sum $g + \beta w$ is used for the direction, but the denominator has the sum of the two lengths. It is never smaller than the length of the sum, so $\lambda$ errs on the careful side.

Biases and the numbers of the norm layers are usually left out: they get plain momentum, with $\lambda = 1$ and without decay. They are few, they start at 0 or 1, and their length says nothing about how far they should move.

If the rate stood in front of $v$ in the last formula instead, a fall of the schedule would slow down the old velocity as well. PyTorch's own `SGD` does it that way. Both forms are the same as long as the rate does not change.

LARS trains networks for pictures well and [transformers badly](research-lamb-update).

## Afterwards

<details>
<summary>What does LARS make equal for all layers?</summary>

The share of its own length by which a layer changes in one step. The size of its gradient plays no part.

</details>

<details>
<summary>Why does plain descent with one learning rate fail with very large batches?</summary>

Large batches need a large rate. Some layers have small weights and large gradients, and one step changes them completely. The network then diverges because of a single layer.

</details>

<details>
<summary>Why does a run with LARS need a learning rate that falls to 0?</summary>

The length of the steps depends on the weights and not on the gradient. So the steps do not get shorter near the minimum by themselves.

</details>
