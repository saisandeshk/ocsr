---
name: seq-attention-mha-concat-output-projection
title: "Bring the heads together again"
tags: [transformers, attention]
difficulty: Intermediate
---

## Statement

After [the heads have attended](seq-attention-mha-split-heads), each of them holds a short vector for every position. The next layer wants one vector of the full length again. So the parts are put side by side, and a last linear layer mixes them. Without this layer, the numbers of head 0 would never meet those of head 1 inside the attention.

**The parts side by side.** `concat_heads(x)` turns `(B, H, T, d)` into `(B, T, H * d)`. For every position, the numbers of head 0 come first, then those of head 1. It undoes `split_heads` exactly.

**The whole layer.** `multi_head_attention(query, key, value, num_heads, weight_o, bias_o, mask=None)` lets the heads attend, puts them side by side and applies the last linear layer:

$$\text{output} = \operatorname{concat}(\text{head}_1, \dots, \text{head}_H)\, W_o^\top + b_o$$

It returns `(output, weights)`, `(B, T_q, D)` and `(B, H, T_q, T_k)`. `weight_o` is `(D, D)` and `bias_o` is `(D,)`. The weight has the shape that PyTorch uses, outputs first, which is where the transpose comes from. `multi_head_attention_per_head` is there for you.

### Example

Two heads, two positions, two numbers for each head. Position 0 has `[1 2]` in head 0 and `[5 6]` in head 1.

```python
x = np.array([[[[1, 2], [3, 4]],
               [[5, 6], [7, 8]]]])
print(x.shape)
print(concat_heads(x))
```

```text output
(1, 2, 2, 2)
[[[1 2 5 6]
  [3 4 7 8]]]
```

### Rules

- `concat_heads(split_heads(x, H))` is `x`.
- The mask fits `(B, H, T_q, T_k)` and is added to the scores.
- The weights come back for every head, as they were.
- No loop over the heads. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: backward through the cut</summary>

`split_heads` cut the last axis and then exchanged two axes. What has to come first on the way back?

</details>

<details>
<summary>Hint 2: when reshape may join two axes</summary>

`reshape` joins two axes correctly if they stand side by side and in the right order: heads first, then the numbers of a head. Where do the heads stand before the exchange?

</details>

<details>
<summary>Hint 3: which side the weight is on</summary>

For a single vector $x$, a PyTorch layer computes $W x + b$ with $W$ of shape (outputs, inputs). Your vectors are rows. See [the linear layer](dl-training-linear-forward).

</details>

## Explanation

`concat_heads` does the two steps of `split_heads` in reverse. The heads go back behind the positions, `(B, T, H, d)`, and then the last two axes are joined. If you leave out the exchange, `reshape` reads all positions of head 0 before it comes to head 1. The shape is right, and position 0 has the numbers of positions 0 and 1 of the same head. If the weights look fine and the network learns badly, look here first.

The last layer is not there for the shape, which is right already. The heads work side by side without knowing of each other, and a sum over all of them, with learned weights, is the first place where one position combines what its heads have found.

In `torch.nn.MultiheadAttention` this layer is `out_proj`. It returns the mean of the weights over the heads unless you pass `average_attn_weights=False`, so a comparison with your weights needs that argument.

### Complexity

- Time: $O(B \cdot T_q \cdot D^2)$ for the last layer, beside the attention itself.

## Afterwards

<details>
<summary>In which order do you undo the cut into heads?</summary>

First exchange the axes of heads and positions, then join the heads with their numbers. A `reshape` without the exchange mixes positions.

</details>

<details>
<summary>What is the last linear layer of multi-head attention for?</summary>

It mixes the results of the heads. Until then, each head only knows its own part of the vector.

</details>
