---
name: problem-119-two-layer-mlp-backward
title: Which weight is to blame?
tags: [neural-networks, backpropagation, gradients]
difficulty: Advanced
---

## Statement

A network has given a wrong answer. Hundreds of weights had a part in it. Which ones should change, in which direction, and how much? Trying them one at a time takes one run per weight. *Backpropagation* answers for all of them with one run back through the network: it passes the blame from the output to the layer before, and from there further on.

The network is that of [the last problem](problem-118-two-layer-mlp-forward): $h = \max(0, W_1 x + b_1)$ and $\hat y = W_2 h + b_2$. Its function `forward` is there already, and returns the pair `(hidden, output)`. The error over $N$ examples is

$$L = \frac{1}{2N} \sum_{n=1}^{N} \lVert \hat y_n - y_n \rVert^2$$

Write `gradients(X, Y, W1, b1, W2, b2)`. `X` is $(N, D)$ and `Y` is $(N, K)$. Return the pair of $L$, as a `float`, and a tuple with the gradients for `W1`, `b1`, `W2` and `b2`. Each one has the shape of the array that it belongs to.

### Example

With these gradients, a network with 20 hidden numbers learns a sine curve from 50 points.

```python
rng = np.random.default_rng(0)
X = np.linspace(-3, 3, 50)[:, None]
Y = np.sin(X)
weights = [rng.normal(size=(20, 1)), rng.normal(size=20)]
weights += [rng.normal(size=(1, 20)) / 5, np.zeros(1)]
for step in range(2001):
    loss, grads = gradients(X, Y, *weights)
    if step % 500 == 0:
        print(step, round(loss, 5))
    weights = [w - 0.05 * g for w, g in zip(weights, grads)]
```

```text output
0 0.92738
500 0.0062
1000 0.00293
1500 0.00158
2000 0.00095
```

### Rules

- The slope of $\max(0, z)$ is 0 for $z \le 0$ and 1 for $z > 0$.
- No loops in Python, and no differences.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: begin at the end</summary>

How does $L$ change if one entry of the output grows a little? That gives a table $(N, K)$, the blame of each output.

</details>

<details>
<summary>Hint 2: one layer back</summary>

An output is $\sum_i w_{ki} h_i + b_k$. How much blame does the weight $w_{ki}$ get from one example? And how much does the hidden number $h_i$ get from all outputs together?

</details>

<details>
<summary>Hint 3: the shapes help</summary>

The gradient for `W2` is $(K, H)$. You have a table $(N, K)$ and one $(N, H)$. There is one product with this shape, and it adds up over all examples.

</details>

## Theory

### The chain rule, from the back to the front

Write $\delta_{nk} = \partial L / \partial \hat y_{nk} = \frac{1}{N} (\hat y_{nk} - y_{nk})$. Every weight of the second layer acts on $L$ only through the outputs, and $\partial \hat y_{nk} / \partial w_{ki} = h_{ni}$. The effects through all examples add up:

$$\frac{\partial L}{\partial (W_2)_{ki}} = \sum_n \delta_{nk}\, h_{ni}, \qquad \frac{\partial L}{\partial (b_2)_k} = \sum_n \delta_{nk}$$

As matrices, the first one is $\delta^\top h$. The hidden number $h_{ni}$ acts on all outputs of example $n$, so its blame is $\sum_k \delta_{nk} w_{ki}$, or $\delta W_2$. The number before the cut gets the same blame if it was positive, and none if it was cut off:

$$\varepsilon = (\delta\, W_2) \odot [h > 0]$$

Now the first layer looks like the second one: $\varepsilon$ in place of $\delta$, and $X$ in place of $h$.

## Explanation

A weight's blame is a product: how wrong the output was, times how strongly the input of this weight was on. A weight whose input was 0 had no part in the answer.

The run forward has to come first, since the run back needs $h$. That is why training takes far more memory than using a network: all numbers in between are kept until they are needed.

A hidden number that is cut off for *all* examples gets no blame at all, so its weights never change again. Such a unit is called dead. A learning rate that is too high can kill many of them.

The two runs cost about the same, whatever the number of weights. Trying each weight on its own would take one run for each of them. This is the whole reason why networks with billions of weights can be trained. [Differences](dl-core-numerical-gradient-checking) are still the best test for the formulas.

The bias is a weight whose input is always 1. So its gradient is the sum of the blame over the examples. Forgetting this sum, or taking a mean when $L$ has divided by $N$ already, is the most frequent mistake here.

## Afterwards

<details>
<summary>In which order does backpropagation go through the layers, and why?</summary>

From the last to the first. The blame of a layer is computed from that of the layer after it.

</details>

<details>
<summary>What is the gradient of a weight of a linear layer, for one example?</summary>

The blame of its output times the value of its input.

</details>

<details>
<summary>Why does a hidden unit that is cut off for all examples stay as it is?</summary>

The slope there is 0, so no blame passes through it, and its weights get the gradient 0.

</details>
