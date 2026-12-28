---
name: research-ppo-total-loss
title: A bonus for staying undecided
tags: [reinforcement-learning, entropy, gradients]
difficulty: Intermediate
---

## Statement

A model that is trained for reward alone settles on one answer. If another one is only a little worse, it dies out too, and the model has nothing left to try. So the goal of the training usually has a second part: a bonus for the *entropy*, which is large while the model is still undecided. The third part of the loss in [PPO](rl-alignment-ppo-clipped-surrogate-objective) trains the value model and is not needed here.

Take one question with $K$ possible answers and their rewards $r$. The model has a score $z_k$ for each, and its probabilities are $p = \text{softmax}(z)$. The goal is

$$J = \sum_k p_k r_k + \beta H(p) \qquad\qquad H(p) = -\sum_k p_k \ln p_k$$

- `goal(scores, rewards, beta)` returns $J$ as a `float`.
- `gradient(scores, rewards, beta)` returns the derivative of $J$ with respect to each score, $(K,)$.

### Example

Climbing with this gradient, for three sizes of the bonus. The second answer is nearly as good as the first. In the last column stands the model that the climb should end at, says the theory below.

```python
def softmax(x):
    e = np.exp(x - x.max())
    return (e / e.sum()).round(2)

rewards = np.array([1.0, 0.9, 0.0])
for beta in (0.01, 0.1, 1.0):
    scores = np.zeros(3)
    for _ in range(20_000):
        scores += gradient(scores, rewards, beta)
    print(f"{beta:4}  {softmax(scores)}  {softmax(rewards / beta)}")
```

```text output
0.01  [1. 0. 0.]  [1. 0. 0.]
 0.1  [0.73 0.27 0.  ]  [0.73 0.27 0.  ]
 1.0  [0.44 0.4  0.16]  [0.44 0.4  0.16]
```

### Rules

- `scores` and `rewards` are $(K,)$. `beta` is at least 0.
- Scores can be 1,000 apart. Then some probabilities are 0 as floats, and neither `nan` nor a warning may come out.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one weight for each answer</summary>

Write the entropy into the sum: $J = \sum_k p_k (r_k - \beta \ln p_k)$. Call the bracket $a_k$. It is what an answer is worth now, with a bonus for being rare.

</details>

<details>
<summary>Hint 2: the softmax in between</summary>

For any function of $p$, the derivative with respect to the score $z_k$ is $p_k \left(g_k - \sum_j p_j g_j\right)$, where $g$ are the derivatives with respect to $p$. What is $g_k$ here? A part that is the same for all $k$ drops out.

</details>

<details>
<summary>Hint 3: the logarithm of a tiny probability</summary>

`np.log(p)` is $-\infty$ where $p$ has become 0. The logarithm of a softmax can be computed without the softmax: scores minus the logarithm of the sum of their exponentials, with the largest score taken off first.

</details>

## Theory

### The gradient

The derivative of $p_k \ln p_k$ is $\ln p_k + 1$. So $g_k = r_k - \beta \ln p_k - \beta = a_k - \beta$. The $\beta$ is the same for all and drops out:

$$\frac{\partial J}{\partial z_k} = p_k \left(a_k - \sum_j p_j a_j\right)$$

An answer gets likelier if it is worth more than the average, where rare answers get a bonus.

### Where it ends

The climb stops when all $a_k$ are the same. Then $\beta \ln p_k = r_k - \text{const}$, and so

$$p_k = \frac{e^{r_k / \beta}}{\sum_j e^{r_j / \beta}}$$

That is a softmax of the rewards, and $\beta$ is its *temperature*. A small $\beta$ gives a model that always says the best answer, a large one a model that hardly cares. The size of the bonus decides how greedy the trained model will be.

## Explanation

In games, $\beta$ is often 0.01. In language models, the bonus for the entropy is usually replaced by a penalty for the [distance to the model at the start](lm-kl-penalized-rewards). The same steps then lead to $p_k \propto p^{\text{ref}}_k\, e^{r_k/\beta}$: the old model, tilted towards the reward. With a reference that finds all answers equally likely, both are the same.

With a $\beta$ of exactly 0, the climb goes on forever: the probability of the best answer comes ever closer to 1, more and more slowly, since the gradient has the factor $p_k$ of the answers that are still to be pushed down.

The logarithms come from the scores and not from the probabilities. $p \ln p$ goes to 0 for small $p$, but a computer sees $0 \cdot (-\infty)$ and says `nan`.

## Afterwards

<details>
<summary>To which model does a training with an entropy bonus lead?</summary>

To a softmax of the rewards, divided by the size of the bonus. So the bonus works as a temperature.

</details>

<details>
<summary>What is the bonus for the entropy good for?</summary>

It keeps answers alive that are nearly as good. Without it, the model settles on one and has nothing left to try.

</details>
