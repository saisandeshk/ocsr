---
name: dl-activation-softmax
title: The gradient of softmax without its Jacobian
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

With ReLU or tanh, each output depends on one input. In a softmax, every output depends on every input of its row, because they share one sum. So its backward pass is no longer a multiplication element by element.

**Forward.** `softmax_forward(x)` turns every row along the last axis into probabilities:

$$p_i = \frac{e^{x_i}}{\sum_k e^{x_k}}$$

**Backward.** `softmax_backward(grad_output, output)` gets $g_i = \partial L / \partial p_i$ and the output $p$, and returns $\partial L / \partial x$. For one row of $n$ numbers, the slopes form a table of $n$ by $n$, the Jacobian:

$$\frac{\partial p_i}{\partial x_j} = \begin{cases} p_i\,(1 - p_i) & i = j \\ -p_i\, p_j & i \ne j \end{cases}$$

The chain rule adds up all the ways from $x_j$ to the loss:

$$\frac{\partial L}{\partial x_j} = \sum_i g_i\, \frac{\partial p_i}{\partial x_j}$$

Put the table into the sum, on paper, until no table is left. A vocabulary has 50,000 tokens and more, and the table would have the square of that.

### Example

Two classes with probability 1/2 each, and a loss that grows with the first of them. Raising the first score raises the loss, and raising the second lowers it.

```python
p = softmax_forward(np.array([[0.0, 0.0]]))
print(p)
print(softmax_backward(np.array([[1.0, 0.0]]), p))
```

```text output
[[0.5 0.5]]
[[ 0.25 -0.25]]
```

### Rules

- Any number of axes may stand before the last one. Every row is on its own.
- Scores may be large: `[1000.0, 1000.0]` gives `[0.5, 0.5]`, without an overflow.
- The backward pass builds no table of $n$ by $n$. A test watches how much memory it takes.

### Hints

<details>
<summary>Hint 1: one case in place of two</summary>

Both cases of the table have the term $-p_i\, p_j$. On the diagonal, something is added to it. What is it?

</details>

<details>
<summary>Hint 2: take the sum apart</summary>

Now the sum over $i$ falls into two parts. In the first, only $i = j$ is left. In the second, $p_j$ does not depend on $i$ and can be taken out. What remains under the sum is one number for the whole row.

</details>

<details>
<summary>Hint 3: rows in a batch</summary>

That one number per row has to be subtracted from every $g_j$ of its row. In which shape does it broadcast? For the forward pass, `exp` stays small when the largest score of each row is subtracted first.

</details>

## Theory

### From the table to one sum

Both cases together are $\partial p_i / \partial x_j = p_i\,(\delta_{ij} - p_j)$, where $\delta_{ij}$ is 1 for $i = j$ and 0 otherwise. In the chain rule:

$$\frac{\partial L}{\partial x_j} = \sum_i g_i\, p_i\, \delta_{ij} - \sum_i g_i\, p_i\, p_j = p_j \Big( g_j - \sum_i g_i\, p_i \Big)$$

The sum in the bracket is the mean of $g$, weighted by the probabilities. A score gets a positive gradient if its $g_j$ lies above that mean, and a negative one if it lies below. The gradients of a row add up to 0. This fits: adding the same number to all scores changes no probability, so the loss does not move in that direction.

## Explanation

The mean is taken with `keepdims=True` and has the shape `(..., 1)`, so it broadcasts along the row it came from. The whole backward pass costs one pass over the numbers in place of $n^2$ products per row.

The usual mistake is to copy the sigmoid and return `grad_output * output * (1 - output)`. That is the diagonal of the table alone. It looks plausible, and it is wrong as soon as a second class exists.

In training, a softmax is nearly always followed by the logarithm of the cross-entropy. There $g_i = -1/p_i$ for the true class and 0 for the others, and the formula shrinks to $p_j - y_j$: probability minus target. `torch.nn.functional.cross_entropy` takes the scores and uses this shortcut, so it never divides by a tiny $p$.

### Complexity

- Time: $O(n)$ for a row of $n$ scores, both ways.
- Space: $O(n)$. The Jacobian would take $O(n^2)$.

## Afterwards

<details>
<summary>Why can the backward pass of softmax not go element by element?</summary>

All outputs of a row share one sum. When one score rises, its probability rises and all others fall, so each score has a slope for every output.

</details>

<details>
<summary>Why do the gradients for the scores of a row add up to 0?</summary>

Adding the same number to every score leaves the probabilities as they are. So the loss does not change in that direction, and the slope along it, the sum of the gradients, is 0.

</details>

<details>
<summary>What is the gradient of softmax followed by cross-entropy, for the scores?</summary>

$p - y$, the probabilities minus the target, which is 1 for the true class and 0 for the others.

</details>
