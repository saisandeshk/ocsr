---
name: dl-training-gradient-clipping
title: Shorter, but in the same direction
tags: [deep-learning, optimizers]
difficulty: Beginner
---

## Statement

Now and then a batch brings a gradient that is a hundred times longer than the others. One such step throws the weights far away, and what was learned in an hour is gone. Clipping puts a limit on the length of the step and leaves its direction alone.

The length is that of all gradients of the network together, as if they stood one behind the other in a single long vector:

$$\lVert g \rVert = \sqrt{\sum_{\text{all arrays}} \; \sum_{\text{all elements}} g_i^2}$$

- `compute_global_norm(grads)` returns this length for a list of arrays, as a number.
- `clip_grad_norm(grads, max_norm)` returns a list of new arrays. If the length is above `max_norm`, all of them are multiplied by the same factor, so that it becomes `max_norm`. If not, they come back with the same values.

### Example

The arrays $(3, 4)$ and $(12)$ have the length $\sqrt{9 + 16 + 144} = 13$ together. With a limit of 6.5, everything is halved, also the first array, which is not too long by itself.

```python
grads = [np.array([3.0, 4.0]), np.array([[12.0]])]
print(compute_global_norm(grads))
clipped = clip_grad_norm(grads, 6.5)
print(clipped[0].round(3), clipped[1].round(3))
```

```text output
13.0
[1.5 2. ] [[6.]]
```

### Rules

- One factor for all arrays. If each were limited by itself, the step would point somewhere else.
- A gradient that is short enough is not changed, and never made longer.
- The length of the result may be off by a millionth of `max_norm`.
- Gradients that are all 0 give no `nan`. What is passed in stays as it is.

### Hints

<details>
<summary>Hint 1: the length of several arrays</summary>

You do not need to put them together. The sum of the squares can be taken for each array first. Where does the root go?

</details>

<details>
<summary>Hint 2: the factor</summary>

By which number do you have to multiply a vector of length 13 so that it has the length 6.5? When is this number above 1, and what do you do then?

</details>

## Theory

### Why all at once

A gradient says two things: a direction, and how steep it is there. If you multiply everything by the same number, the direction stays. If you cut every element off at a limit, or each array by itself, the large ones lose more than the small ones. The step then goes where nobody has measured that the loss falls.

### What it does to the training

A long gradient mostly comes from a place where the loss has a steep wall. The measured slope is right there, and wrong already a little further on. A step in proportion to it goes much too far. With a limit, such a batch counts as one ordinary step, and the next ones find the way back.

## Explanation

$\sqrt{\sum \lVert g_k \rVert^2}$ is the length of the whole, where $\lVert g_k \rVert$ is that of one array. The sum of the lengths, without squares, would be too large.

`max_norm / (norm + 1e-6)` is what PyTorch computes too. The small number prevents a division by 0. It makes the result shorter than the limit by about a millionth, which nobody notices.

`torch.nn.utils.clip_grad_norm_` changes the gradients in place and returns the length from before. Write that number down in every training. It is one of the first things to look at when a loss goes wrong: a length that grows over many steps announces trouble before the loss shows it.

With Adam a limit still helps, although its steps have about the same length anyway. A single huge gradient would stay in the average of the squares for hundreds of steps and make all steps short for that time.

## Afterwards

<details>
<summary>Why are all gradients multiplied by the same factor, and not each array limited by itself?</summary>

So that the direction of the step stays the same. Different factors would turn it.

</details>

<details>
<summary>Two arrays have gradients of the lengths 3 and 4. How long is the whole gradient?</summary>

5: the root of the sum of the squares.

</details>

<details>
<summary>Where in the training loop does clipping belong?</summary>

After `backward` and before the step of the optimizer. With accumulated gradients after the last part, and with a loss that was scaled for mixed precision after the scaling was undone.

</details>
