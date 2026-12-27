---
name: lm-linear-probe
title: "A linear probe: is it in there?"
tags: [interpretability, probing, logistic-regression]
difficulty: Intermediate
---

## Statement

Does layer 5 of a model know whether a sentence is about the past? You cannot see it by looking at the numbers. A probe answers the question with a second, tiny model: collect the activations of many sentences, mark each one with 0 or 1, and train a logistic regression to tell them apart. If a straight cut can do it, the information is there, and in a form that the next layer can read with one matrix.

The probe is a direction $w$ and a number $b$. It says 1 where $x \cdot w + b > 0$. Training starts at zeros and takes plain gradient steps on the mean cross-entropy plus a penalty $\frac{\lambda}{2}\lVert w\rVert^2$. With $p = \sigma(Xw + b)$:

$$w \leftarrow w - \eta\left(\frac{1}{N}X^{\top}(p - y) + \lambda w\right) \qquad b \leftarrow b - \eta\,\frac{1}{N}\sum_i (p_i - y_i)$$

- `train_linear_probe(X, y, steps, lr, l2)` takes the activations `(N, d)` and the marks `(N,)`, and returns `(w, b)`, an array `(d,)` and a `float`. $\eta$ is `lr` and $\lambda$ is `l2`.
- `probe_accuracy(X, y, w, b)` returns the share of rows that the probe gets right, a `float`.
- `probe_layers(acts, y, n_train, steps, lr, l2)` takes the activations of all layers, `(L, N, d)`. For each layer it trains a probe on the first `n_train` examples and measures it on the others. It returns `(L,)`.

`sigmoid(x)` is there for you.

### Example

The mark says whether two numbers $a$ and $b$ differ. The first layer holds both numbers, so the information is complete, but no straight cut separates the marks, and the probe is as good as a coin. The second layer has also computed $a \cdot b$.

```python
a = np.array([-1, -1, 1, 1] * 2)
b = np.array([-1, 1, -1, 1] * 2)
y = (a != b).astype(int)
acts = np.stack([np.stack([a, b, 0 * a], axis=1),
                 np.stack([a, b, a * b], axis=1)])
print(acts.shape, y)
print(probe_layers(acts, y, n_train=4, steps=50, lr=1.0, l2=0.0))
```

```text output
(2, 8, 3) [0 1 1 0 0 1 1 0]
[0.5 1. ]
```

### Rules

- Both gradients of a step are computed with the same `w` and `b`, and the penalty does not touch `b`.
- A score of exactly 0 means 0.
- `probe_layers` never measures on an example that the probe was trained on.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: one error per example</summary>

$p - y$ appears in both gradients. What is its shape? For the gradient of `w` it has to become `(d,)`.

</details>

<details>
<summary>Hint 2: the old values</summary>

If you change `w` first and then compute the gradient of `b`, which `w` does it use?

</details>

<details>
<summary>Hint 3: two parts of each layer</summary>

For one layer, `X[:n_train]` is for training. Which slice is left for measuring, and which marks belong to it?

</details>

## Theory

### What a good score does not say

With $d$ numbers per example, a probe can separate up to $d + 1$ examples in any way you like, as long as no unlucky coincidence prevents it. So with 1000 activations per word and 500 words, it learns even marks that a coin has thrown. A high score on the training examples says nothing. On new examples it has to do better than chance.

A good score on new examples says that the information is there. It does not say that the model uses it: the probe is your model, not a part of the one that you look at. To find out, you have to change the activations and watch the output, as in [activation patching](lm-activation-patching).

## Explanation

The gradient of the cross-entropy behind a sigmoid is prediction minus mark, so one step takes two lines. The two new values are assigned together. Written one after the other, the gradient for `b` would come from a mixture of old and new.

The probe is kept weak on purpose. A larger network might compute the product $a \cdot b$ of the example by itself and then report that the first layer has the answer. That would be true of its own work, not of the layer. A linear probe can only find what is laid out ready to be read.

In practice one uses `LogisticRegression` of scikit-learn, which finds the minimum with a better method than plain steps. Its `C` is the inverse of the penalty. Activations are also often standardized first, with the mean and the spread of the training examples.

## Afterwards

<details>
<summary>What does a linear probe tell you, and what not?</summary>

That the information can be read from the activations with one straight cut. Not that the model uses it.

</details>

<details>
<summary>Why must the accuracy of a probe be measured on new examples?</summary>

With as many numbers as examples, a probe separates any marks, even random ones.

</details>

<details>
<summary>Why is a probe kept linear?</summary>

A stronger one could compute the answer itself. Then its score would no longer say what the layer holds.

</details>
