---
name: research-byol-loss
title: Two views, and nobody to push away (BYOL)
tags: [self-supervised, embeddings, gradients]
difficulty: Advanced
---

## Statement

Two views of the same picture should get similar vectors. If this is all a network is asked for, there is a perfect answer that is worth nothing: give every picture the same vector. [Other methods](research-simclr-nt-xent) prevent it by pushing different pictures apart. BYOL pushes nobody and still does not collapse. You build it for a network of single matrices, and then take its two safeguards away.

There are three matrices. The *online* network turns views $x$, $(N, D)$, into $h = x W$ and then *predicts* $p = h Q$. The *target* network gives $z = y T$ for the other view $y$. The loss is

$$L(p, z) = \frac{1}{N} \sum_i \left(2 - 2\, \frac{p_i \cdot z_i}{\lVert p_i \rVert \lVert z_i \rVert}\right)$$

Write two functions:

- `byol_loss(p, z)` returns the pair of the loss, a `float`, and its gradient with respect to `p`, $(N, K)$.
- `byol_gradients(W, Q, T, a, b)` takes two views `a` and `b` of the same pictures, both $(N, D)$, with `W` and `T` as $(D, K)$ and `Q` as $(K, K)$. Each view plays both parts: the full loss is $L(aWQ,\, bT) + L(bWQ,\, aT)$. Return the triple of this loss and its gradients with respect to `W` and `Q`. The target counts as a constant, and no gradient goes to `T`.

`train(predictor, stop_gradient)` is there for you, and so is `alike(Z)`, the length of the mean of all directions: 1 if all vectors point the same way.

### Example

Two of six features are nearly the same in both views, the other four are noise that is new in each view. Full BYOL, then without the predictor ($Q$ stays the identity), and then without the target network and its constant values ($T = W$, and gradients flow through both sides).

```python
for name, choice in [("BYOL", (True, True)), ("no predictor", (False, True)),
                     ("no target network", (True, False))]:
    loss, vectors = train(*choice)
    print(f"{name:18} loss {loss:.3f}   alike {alike(vectors):.2f}")
```

```text output
BYOL               loss 0.721   alike 0.58
no predictor       loss 0.000   alike 1.00
no target network  loss 0.000   alike 1.00
```

The perfect loss belongs to the two networks that say the same about every picture.

### Rules

- No row of $p$ or $z$ is all zeros. Their lengths play no part in the loss.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the gradient of a cosine</summary>

Let $\hat p$ and $\hat z$ be the rows with length 1, and $c = \hat p \cdot \hat z$. The gradient of $c$ with respect to $p$ is $\frac{\hat z - c\, \hat p}{\lVert p \rVert}$. It is at a right angle to $p$, because making $p$ longer does not change the cosine.

</details>

<details>
<summary>Hint 2: back through two matrices</summary>

For $p = x W Q$ and $G$ as the gradient with respect to $p$, the gradient for $Q$ is $(xW)^T G$, and the one for $W$ is $x^T (G Q^T)$.

</details>

<details>
<summary>Hint 3: two parts, one function</summary>

Both parts of the loss are the same computation with `a` and `b` swapped. Add the losses and the gradients.

</details>

## Explanation

How can BYOL not collapse, when the collapse has the lowest loss? Because it does not walk downhill on that loss. The gradient treats the target as a constant, so it only says how the online network should change to match a target that stands still. Then the target follows a little, with [the slow average](research-moco-enqueue) of the online weights. The two together are not the gradient of any single loss, and the collapsed state, although it stands still too, does not attract them.

The predictor is the second piece. If $Q$ is always the best prediction of $z$ from $h$, then the online network improves most in those directions in which the target already differs from picture to picture. Differences that both views share are strengthened, and noise is not. A full explanation is still a subject of research. For matrices as in this example, the behavior has been worked out exactly.

Your example shows both. Take one of the pieces away, and all pictures end up with the same vector, in a loss of 0. So in this field a falling loss proves nothing. One has to look at the vectors, for example at how different they are, or how well a simple classifier works on them.

A later method, SimSiam, found that the slow average is not needed: the target can be the online network itself, as long as no gradient flows through it. The constant target and the predictor are what counts.

## Afterwards

<details>
<summary>What is a collapse, and what does the loss say about it?</summary>

All pictures get the same vector. Two views then always agree, so the loss is at its minimum of 0, although the network has learned nothing.

</details>

<details>
<summary>What does "stop-gradient" mean here?</summary>

The target vectors are used as fixed numbers. The gradient says how the prediction should move towards the target, never how the target should move towards the prediction.

</details>

<details>
<summary>Why does the online network have one matrix more than the target?</summary>

It has to predict the vector of the other view instead of being equal to it. Without this predictor, the network collapses.

</details>
