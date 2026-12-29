---
name: txf-backward-by-hand
title: Train a transformer without autograd
tags: [transformers, backpropagation, attention]
difficulty: Mastery
---

## Statement

Everybody calls `loss.backward()`. Here you are `backward()`. The model is small and complete: embeddings and positions, attention, a feed-forward network, two normalizations, two residual connections, and an output that uses the embeddings again. When all gradients are right, it learns a sentence by heart and writes it down from its first letter.

The parameters are a dictionary `p`. With `T` letters, a vocabulary of size `C` and a width `d`:

$$X = \text{embed}[\text{tokens}] + \text{place}[{:}T] \qquad A = \text{norm}(X)$$
$$P = \text{softmax}\!\left(\frac{(A\,W_{query})(A\,W_{key})^\top}{\sqrt{h}} + \text{mask}\right) \qquad H = X + P\,(A\,W_{value})\,W_{out}$$
$$Y = H + \text{relu}(\text{norm}(H)\,W_{up})\,W_{down} \qquad Z = Y\,\text{embed}^\top$$

`norm` divides each row by the square root of the mean of its squares. The loss is the mean of $-\ln \text{softmax}(Z_t)$ at the letter that really comes next. All of this is given: `norm(X)`, `weights(A, p)`, which returns $P$, `attention(A, p)`, `scores(p, tokens)`, which returns $Z$, and `loss(p, tokens)`.

In the following, `G` is always the gradient of the loss at the *output* of a part. Write three functions.

- `norm_backward(G, X)` returns the gradient at `X`, where `G` is the one at `norm(X)`. All shapes are `(T, d)`.
- `attention_backward(G, A, p)` returns a pair: the gradient at `A`, `(T, d)`, where `G` is the one at `attention(A, p)`, and a dictionary with the gradients of `"query"`, `"key"`, `"value"` and `"out"`.
- `gradients(p, tokens)` returns the loss and a dictionary with the gradients of all parameters. `tokens` has `T + 1` integers: the model reads all but the last one, and it should predict all but the first one.

### Example

One line, 200 steps, and then the model writes on its own.

```python
text = "to be or not to be that is the question"
letters = sorted(set(text))
tokens = np.array([letters.index(c) for c in text])
p = start(len(letters), len(text), np.random.default_rng(0))
for step in range(201):
    value, slope = gradients(p, tokens)
    if step % 50 == 0:
        print(step, round(value, 3))
    p = {name: p[name] - 0.3 * slope[name] for name in p}

written = tokens[:1]
while len(written) < len(text):
    written = np.append(written, scores(p, written)[-1].argmax())
print("".join(letters[i] for i in written))
```

```text output
0 3.035
50 0.013
100 0.005
150 0.003
200 0.002
to be or not to be that is the question
```

### Rules

- The shapes are `embed` `(C, d)`, `place` `(L, d)` with `L >= T`, `query` and `key` `(d, h)`, `value` `(d, v)`, `out` `(v, d)`, `up` `(d, m)` and `down` `(m, d)`. A gradient has the shape of its parameter. All sizes can be different.
- Everything has the type `float64`. The loss is a `float`. Compute what you need from the forward pass again, and change nothing that is passed in.
- The derivative of `relu` at 0 does not matter.
- `gradients` calls the forward pass a fixed number of times, whatever the number of parameters. So no differences.

### Hints

<details>
<summary>Hint 1: one rule for all matrices</summary>

For $Y = XW$ with the gradient $G$ at $Y$: there are only two products of $G$ with $X$ or $W$ that have the right shapes. They are the gradients at $W$ and at $X$. The attention has five such products, and the matrix $P$ is a factor in one of them.

</details>

<details>
<summary>Hint 2: back through a softmax</summary>

If the gradient at the probabilities of one row is $g$, the gradient at the scores is $P \odot (g - \sum_j P_j g_j)$. What does it say about a score that the mask has hidden?

</details>

<details>
<summary>Hint 3: what is used in two places</summary>

`X` goes into the normalization and around it. `H` does so too. `A` goes into three products. And `embed` is used at the beginning and at the end. Wherever something is used twice, its gradients are added. At the beginning, the same letter can stand in several rows.

</details>

## Theory

### The normalization

For one row $x$ with $n = x / r$ and $r = \sqrt{\frac{1}{d} \sum_i x_i^2}$, a small change $\delta$ of $x$ changes $r$ by $\frac{1}{d r} \sum_i x_i \delta_i = \frac{1}{d} \sum_i n_i \delta_i$. So $n$ changes by

$$\frac{\delta}{r} - \frac{x}{r^2} \cdot \frac{1}{d} \sum_i n_i \delta_i = \frac{1}{r}\left(\delta - n \cdot \frac{1}{d} \sum_i n_i \delta_i\right)$$

This is a symmetric matrix times $\delta$, and so the way back uses the same matrix: $\frac{1}{r}\left(g - n \cdot \frac{1}{d} \sum_i n_i g_i\right)$. The part of $g$ in the direction of $x$ disappears. That has to be so, as the length of $x$ does not matter for the output.

### The softmax

From $P_j = e^{s_j} / \sum_k e^{s_k}$ follows $\frac{\partial P_j}{\partial s_k} = P_j (\delta_{jk} - P_k)$. Hence the gradient at $s_k$ is $\sum_j g_j P_j (\delta_{jk} - P_k) = P_k (g_k - \sum_j g_j P_j)$. For the last softmax, together with the logarithm, it becomes shorter: $\text{softmax}(z) - \text{onehot}$.

## Explanation

The backward pass is the forward pass read from the end, and each line has the shape of its forward line. That is a good way to check it before one runs it. A second one is the comparison with differences: change one parameter by $10^{-6}$ and see how the loss moves. The tests do that for every single entry.

Shapes do not catch everything. If one forgets the gradient of `embed` from the output or from the input, all shapes fit, and the model still learns, only worse. Such mistakes live for years in real programs. The same holds for the residual connections, if one passes the gradient on through the branch alone.

`np.add.at` matters for the embeddings. With `grad[tokens] += G`, a letter that occurs five times receives only the last of its five gradients.

A real implementation keeps `A`, `P` and the rest from the forward pass instead of computing them again. That costs memory, and for long texts $P$ is the largest part of it. The method that computes [attention in blocks](flash-attention-backward) avoids exactly this.

Real models have many heads, many blocks, a gain in the normalization and another nonlinearity. No new idea is needed for any of these.

## Afterwards

<details>
<summary>What is the gradient at X and at W for Y = XW?</summary>

With G at Y it is G Wᵀ at X and Xᵀ G at W. The shapes allow nothing else.

</details>

<details>
<summary>What happens to the gradient at a residual connection?</summary>

It is handed on unchanged along the direct way, and the gradient that comes back through the branch is added.

</details>

<details>
<summary>What does it mean for the gradient if the output layer shares its matrix with the embeddings?</summary>

The matrix is used in two places, so its gradient is the sum of two parts: one from the rows that were looked up, and one from the product at the end.

</details>
