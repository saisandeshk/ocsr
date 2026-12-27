---
name: rl-alignment-lora-low-rank-adapters
title: "LoRA: two thin matrices beside a frozen one"
tags: [fine-tuning, lora, llm]
difficulty: Intermediate
---

## Statement

To teach a finished model a new task, you could train all its weights once more. A matrix of 4096 times 4096 has 17 million of them. LoRA freezes it and puts two thin matrices beside it, one that leads down to a few numbers and one that leads up again. With a rank of 8 these are 65 536 weights, and only they learn.

```text
x  --+--  W, frozen  ----------------------(+)--  output
     +--  A (r, in)  --  B (out, r)  -- s --+          s = alpha / r
```

**Forward.** `lora_forward(x, base_weight, base_bias, lora_A, lora_B, alpha, rank)` returns `(output, cache)`. The cache holds whatever you need on the way back.

$$y = x W^\top + b + \frac{\alpha}{r}\, x A^\top B^\top$$

**Backward.** `lora_backward(grad_output, cache, lora_B, alpha, rank)` takes the gradient of the loss at the output and returns `(grad_A, grad_B)`.

| array | shape |
|---|---|
| `x` | `(N, in)` |
| `base_weight`, `base_bias` | `(out, in)`, `(out,)` |
| `lora_A`, `lora_B` | `(r, in)`, `(out, r)` |
| `output`, `grad_output` | `(N, out)` |

`linear_forward(x, weight, bias)` is there for you.

### Example

Training starts with `lora_B` at 0. So the layer does exactly what it did before, and still something can learn: the gradient of `lora_B` is not 0.

```python
rng = np.random.default_rng(0)
x, W, b = rng.normal(size=(5, 4)), rng.normal(size=(3, 4)), np.zeros(3)
A, B = rng.normal(size=(2, 4)), np.zeros((3, 2))
y, cache = lora_forward(x, W, b, A, B, alpha=4, rank=2)
print(np.allclose(y, linear_forward(x, W, b)))
grad_A, grad_B = lora_backward(np.ones((5, 3)), cache, B, alpha=4, rank=2)
print(np.abs(grad_A).max(), np.abs(grad_B).max().round(2))
```

```text output
True
0.0 10.57
```

### Rules

- Never build the product of `lora_B` and `lora_A`. It is as large as the frozen matrix, and a test measures the memory.
- The gradients are sums over the batch, not means. The mean belongs to the loss.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: through the narrow place</summary>

There are two ways to put brackets into $x A^\top B^\top$. Which one goes through an array of only $r$ numbers for each example?

</details>

<details>
<summary>Hint 2: two linear layers</summary>

On the side path, there are two [linear layers](dl-training-linear-backward) without a bias, one after the other. What do you need for the gradient of each: what came in, and what comes back at its output?

</details>

<details>
<summary>Hint 3: the factor</summary>

The scale $\alpha / r$ is a factor in the forward pass. In how many of the two gradients does it appear, and how often?

</details>

## Theory

### Why one of the two starts at zero

With $z = x A^\top$ and $G$ as the gradient at the output, the chain rule gives

$$\nabla_B = s\, G^\top z \qquad\qquad \nabla_A = s\,(G B)^\top x$$

At $B = 0$ the layer starts as the finished model, which is the best place to start from. The gradient of $A$ is 0 then, but that of $B$ is not. After one step $B$ is no longer 0, and $A$ learns too. If both started at 0, both gradients would be 0 forever.

## Explanation

`z` has the shape `(N, r)`. It is all that is needed of the first layer for the gradient of the second, so it goes into the cache, together with `x`. The frozen matrix has no gradient here. In the whole model, the gradient still has to go through it to the layers below, as `grad_output @ base_weight`.

The scale $\alpha / r$ keeps the size of the side path about the same when you try another rank. It works like a learning rate for the adapter.

After the training, $W + s\,BA$ can be computed once and put in the place of $W$. The finished layer then costs nothing extra. Or you keep the two apart and have a file of a few megabytes for each task.

## Afterwards

<details>
<summary>How many weights does LoRA train for a matrix (out, in) with rank r?</summary>

$r \cdot (\text{in} + \text{out})$ instead of $\text{in} \cdot \text{out}$.

</details>

<details>
<summary>Why does B start at zero and A does not?</summary>

With $B = 0$ the model starts unchanged. $A$ must be different from 0, or the gradient of $B$ would be 0 as well and nothing would ever learn.

</details>

<details>
<summary>What does LoRA cost when the model is used?</summary>

Nothing, if you add $s\,BA$ to the frozen matrix once after the training.

</details>
