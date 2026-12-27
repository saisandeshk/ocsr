---
name: txf-modern-pre-norm-vs-post-norm
title: "Norm before or after: what happens to the size"
tags: [transformers, normalization]
difficulty: Intermediate
---

## Statement

The first transformer normalized each sum: go through the layer, add, then norm. Models today normalize the copy that goes into the layer, and leave the sum alone. Both have the same parts and the same number of weights. The difference shows when many blocks are stacked, in how large the vectors get.

```text
pre-norm:   x --+-- norm -- layer --(+)--     the line is never normalized
                +--------------------+

post-norm:  x --+-- layer --(+)-- norm --     the line itself is normalized
                +------------+
```

**The other block.** `post_norm_transformer_block_forward(x, num_heads, …, mask=None, eps=1e-5)` takes the same weights as the [pre-norm block](txf-block-assemble-full-block). Attention comes first and gets `x` as it is, then the addition, then norm 1 with `gamma1` and `beta1`. The feed-forward layer follows in the same way, with norm 2.

**The measurement.** `sizes_along_the_stack(block, x, num_heads, blocks_params)` sends `x` through a stack. `block` is one of the two block functions, and `blocks_params` is a list with a dictionary of weights for each block. It returns a list with the size of the vectors before the first block and after each one, so one number more than there are blocks. The size is the root of the mean square over all numbers.

`layer_norm_forward`, `residual_connection`, `feedforward_sublayer`, `multi_head_attention` and `transformer_block_forward`, which is the pre-norm block, are there for you.

### Example

Each block here adds nothing but a bias of 1, twice, and the norms are neutral. In the pre-norm stack the size grows with every block. In the post-norm stack it stays at 1.

```python
d, h = 4, 8
params = dict(weight_o=np.zeros((d, d)), bias_o=np.ones(d),
              ffn_weight1=np.zeros((h, d)), ffn_bias1=np.zeros(h),
              ffn_weight2=np.zeros((d, h)), ffn_bias2=np.ones(d),
              gamma1=np.ones(d), beta1=np.zeros(d),
              gamma2=np.ones(d), beta2=np.zeros(d))
x = np.array([[[1.0, -1.0, 1.0, -1.0]]])
pre, post = transformer_block_forward, post_norm_transformer_block_forward
for block in (pre, post):
    sizes = sizes_along_the_stack(block, x, 2, [params] * 4)
    print([round(s, 2) for s in sizes])
```

```text output
[1.0, 2.24, 4.12, 6.08, 8.06]
[1.0, 1.0, 1.0, 1.0, 1.0]
```

### Rules

- `mask` goes to the attention, and `eps` to both norms.
- The sizes are floats. With an empty stack, the list holds the size of `x`.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: the same parts in another order</summary>

You have three steps for each half of a block: layer, add, norm. In which order do they stand in the lower of the two drawings? What does the layer get now?

</details>

<details>
<summary>Hint 2: the line of post-norm</summary>

After each addition the sum itself is normalized, and this is what the next half starts from. So one name is enough for everything on the line.

</details>

<details>
<summary>Hint 3: one number more than blocks</summary>

The first size is known before the loop begins. What happens in each round, and in which order: measure or compute?

</details>

## Theory

### Why the line of a pre-norm stack grows

Each branch begins with a norm, so what it adds is about as large in block 40 as in block 1. If the added terms point in unrelated directions, their squares add up, and after $n$ terms of size $s$ the line has the size

$$\sqrt{x^2 + n s^2}$$

which grows like $\sqrt{n}$. In the example all terms point the same way, and the size grows like $n$. In both cases, what a late block adds is small compared with the line, and one more norm is needed after the last block.

### And why post-norm is harder to train

There, every block ends with a norm, so the size stays. But the way past the layers now leads through all these norms. On the way back, the gradient is multiplied by each of them, and in a deep stack it arrives small at the first layers. The first transformer needed a slow start of the learning rate to get past that. In a pre-norm stack nothing stands on the line.

## Explanation

In the post-norm block, `x` always is the line, normalized after each addition. In the pre-norm block a second name was needed, since the normalized copy and the line are different things.

The function that measures takes the block as an argument. So both kinds go through the same loop, and a difference in the result can come only from the block.

The growing size is not a fault of pre-norm, it is the price for a free way. It is also the reason for the [small first weights](txf-block-stack-blocks) of the layers that write to the line. Some new models take both norms, one in front of each layer and one behind it, inside of the branch. The line stays free there as well.

## Afterwards

<details>
<summary>Where does the norm stand in a pre-norm block, and where in a post-norm block?</summary>

Pre-norm: in the branch, before the layer. Post-norm: on the line, after the addition.

</details>

<details>
<summary>What happens to the size of the vectors in a deep pre-norm stack?</summary>

It grows from block to block, because each one adds terms and nothing normalizes the sum. So there is a norm after the last block.

</details>

<details>
<summary>Why are deep stacks with post-norm harder to train?</summary>

The gradient has to pass a norm after every addition. There is no free way from the end to the first layers.

</details>
