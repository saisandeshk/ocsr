---
name: research-sat-doubly-stochastic
title: Has every part of the picture been looked at? (doubly stochastic attention)
tags: [attention, vision, regularization]
difficulty: Intermediate
---

## Statement

A model describes a picture word by word, and looks at some place of it for each word. Often it falls in love with one spot. All words look at the dog, and nobody mentions the river. There is a simple cure: add up over all words how much each place was looked at, and pay for every place that did not get its due.

The scores of $T$ words for $L$ places are an array $(T, L)$. A softmax along each row gives the weights $\alpha$, and each row adds up to 1. The *coverage* of place $i$ is the sum of its column, and the penalty is

$$P = \sum_{i=1}^{L} \Big( 1 - \sum_{t=1}^{T} \alpha_{ti} \Big)^2$$

If both the rows and the columns add up to 1, a matrix is called *doubly stochastic*.

- `doubly_stochastic_penalty(alpha)` returns $P$ for weights $(T, L)$, as a `float`.
- `penalty_gradient(scores)` returns the gradient of $P$ with respect to the *scores*, $(T, L)$. The softmax lies in between.

### Example

Four words and four places. At the start, all of them prefer place 0. Then only the penalty is at work, by plain gradient descent.

```python
def weights(scores):
    e = np.exp(scores)
    return e / e.sum(axis=1, keepdims=True)

scores = np.random.default_rng(0).normal(size=(4, 4)) + np.array([3.0, 0, 0, 0])
for step in range(501):
    if step in (0, 5, 20, 500):
        alpha = weights(scores)
        print(step, f"penalty {doubly_stochastic_penalty(alpha):.3f}",
              " coverage", *alpha.sum(axis=0).round(2))
    scores = scores - 0.5 * penalty_gradient(scores)
print(weights(scores).round(2))
print(f"{doubly_stochastic_penalty(np.full((12, 196), 1 / 196)):.1f}")
```

```text output
0 penalty 4.596  coverage 2.86 0.36 0.39 0.4
5 penalty 0.140  coverage 1.31 0.81 0.95 0.93
20 penalty 0.001  coverage 1.01 0.98 1.01 1.0
500 penalty 0.000  coverage 1.0 1.0 1.0 1.0
[[0.42 0.12 0.33 0.14]
 [0.14 0.14 0.46 0.26]
 [0.35 0.06 0.13 0.45]
 [0.09 0.68 0.08 0.15]]
172.7
```

The last line is a caption of 12 words for a picture with 196 places, where every place gets the same. There the penalty is large, and cannot be any smaller.

### Rules

- Scores may be large. The softmax does not overflow.
- $T$ and $L$ may differ.
- No loops, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: first without the softmax</summary>

How does $P$ change with $\alpha_{ti}$? The answer is the same for all words $t$. So it is a single row, $(L,)$.

</details>

<details>
<summary>Hint 2: back through a softmax</summary>

If $g$ is the gradient with respect to the weights of a row, then the one for the scores is $\alpha \odot (g - \alpha \cdot g)$: [each number minus the weighted mean](dl-activation-softmax). This has to happen for each row by itself.

</details>

## Theory

### How small can it get?

Every row adds up to 1, so all weights together are $T$, whatever the network does. The coverages $c_i$ share out this total among $L$ places. The sum of $(1 - c_i)^2$ with a fixed sum of the $c_i$ is smallest if all are equal, $c_i = T / L$:

$$P_{\min} = L \left( 1 - \frac{T}{L} \right)^2$$

Only for $T = L$ this is 0. For 12 words and 196 places, it is 172.7. So a penalty that stays high does not mean that something is wrong. What counts is how far it lies above this number. The part below is a constant and has no gradient.

### What it pushes at

The gradient with respect to $\alpha_{ti}$ is $-2\,(1 - c_i)$: the same for all words. The penalty does not care *which* word looks at a place. That is decided by the loss of the words, and the penalty only distributes what is left free. In the example there is no such loss, and the words end up with a mix.

## Explanation

The coverage is the sum over the words, `axis=0`, while the softmax goes over the places, `axis=1`. Both exchanged gives a penalty that is always 0, since the rows add up to 1 by construction. Nothing would complain.

In the paper, this term is added to the loss with a factor. The authors report that it improved the scores of the captions and made them richer.

The same thought helped with translation and with summaries. A model without memory of what it has covered translates one phrase twice and leaves another one out. There, the coverage so far goes into the scores of the next word as an input.

It does not fit everywhere. Sky takes up half of many pictures and deserves one word. A penalty that wants equal shares for all pushes against that, so its factor has to be small.

## Afterwards

<details>
<summary>What does the doubly stochastic penalty ask of the attention?</summary>

That each place gets a total weight of about 1 over all words. So nothing is ignored, and nothing is looked at all the time.

</details>

<details>
<summary>Why does the penalty not reach 0 for a caption with 12 words and a picture with 196 places?</summary>

The weights of each word add up to 1, so there are 12 in all to share out. The places cannot all get 1.

</details>
