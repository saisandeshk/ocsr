---
name: txf-block-assemble-full-block
title: "The transformer block: read, think, and add"
tags: [transformers, llm]
difficulty: Intermediate
---

## Statement

A language model is one block, repeated: 12 times in the small GPT-2, 32 times in Llama 3 with 8 billion parameters. You have all of its parts. What is left is how they are wired, and that is where the mistakes happen, because almost every wiring runs.

The vector of a word goes along a straight line through the block. Twice, a copy leaves the line, is normalized, goes through a layer, and is **added** to the line again:

```text
x --+-- norm 1 -- attention --(+)--+-- norm 2 -- feed-forward --(+)-- result
    |                          |   |                             |
    +--------------------------+   +-----------------------------+
```

Write `transformer_block_forward(x, num_heads, …, mask=None, eps=1e-5)` for `x` of shape `(B, T, d)`. The result has the same shape. The names and shapes of the weights:

| part | weights |
|---|---|
| norm 1, norm 2 | `gamma1`, `beta1` and `gamma2`, `beta2`: `(d,)` |
| attention | `weight_o`: `(d, d)`, `bias_o`: `(d,)` |
| feed-forward | `ffn_weight1`: `(h, d)`, `ffn_bias1`: `(h,)` |
| | `ffn_weight2`: `(d, h)`, `ffn_bias2`: `(d,)` |

The parts are there for you: [`layer_norm_forward`](txf-block-layer-norm-forward), [`multi_head_attention`](seq-attention-mha-concat-output-projection), [`feedforward_sublayer`](txf-block-feedforward-sublayer) and [`residual_connection`](txf-block-residual-connection). To keep the list short, query, key and value are the normalized vectors themselves. A full block has a linear layer for each of them.

### Example

If the last layer of both branches is 0, nothing is added to the line, and the block returns its input. This is the first thing to try with a block of your own.

```python
d, h, rng = 4, 16, np.random.default_rng(0)
x = rng.normal(size=(1, 3, d))
weights = dict(gamma1=np.ones(d), beta1=np.zeros(d),
               gamma2=np.ones(d), beta2=np.zeros(d),
               weight_o=np.zeros((d, d)), bias_o=np.zeros(d),
               ffn_weight1=rng.normal(size=(h, d)), ffn_bias1=np.zeros(h),
               ffn_weight2=np.zeros((d, h)), ffn_bias2=np.zeros(d))
print(np.allclose(transformer_block_forward(x, 2, **weights), x))
weights["bias_o"] = np.array([1.0, 0, 0, 0])
print(transformer_block_forward(x, 2, **weights)[0] - x[0])
```

```text output
True
[[1. 0. 0. 0.]
 [1. 0. 0. 0.]
 [1. 0. 0. 0.]]
```

### Rules

- The norm stands in the branch, before the layer. Nothing on the straight line is normalized.
- The second branch starts from the result of the first addition.
- `mask` goes to the attention, and `eps` to both norms.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: one branch at a time</summary>

Write the first branch and its addition, and give the result a name. The second branch is the same pattern with another layer in it.

</details>

<details>
<summary>Hint 2: what comes back</summary>

`multi_head_attention` returns two things. Which of them do you add?

</details>

<details>
<summary>Hint 3: what is added to what</summary>

There are two versions of the vectors at each branch, before and after the norm. Follow the straight line in the drawing. Which of them does it carry?

</details>

## Explanation

Read it as two sentences. In the first branch, each word reads what the others offer. In the second, it thinks about it by itself. Both only add to what is there.

The usual mistake is to write `x = layer_norm_forward(x, …)` and to go on with this `x`. Then the norm sits on the straight line, and the way past the layers is gone. The block runs, the shapes are right, and deep models learn badly or not at all. A second name, such as `normed`, prevents it.

This order, norm first, is called pre-norm. The paper on the transformer had it the other way: first add, then normalize the sum. GPT-2 moved the norm into the branch, and nearly all models since then have kept it there, because they can be trained with many layers without special care at the start. As the line itself is never normalized, a model of this kind needs one more norm after its last block.

The test of the example is worth keeping. With the last layer of each branch at 0, a block has to be the identity, exactly. It finds a norm on the line, a missing addition, and a branch that starts from the wrong place.

## Afterwards

<details>
<summary>In which order do the parts of a pre-norm block work?</summary>

Norm, attention, add. Then norm, feed-forward layer, add. The norm works on the copy in the branch and not on the line itself.

</details>

<details>
<summary>How can you test the wiring of a block without knowing any right numbers?</summary>

Set the last layer of each branch to 0. The block then has to return its input exactly.

</details>

<details>
<summary>Why does a model with pre-norm blocks need one more norm at its end?</summary>

The line through the blocks is never normalized, and each block adds to it. So its numbers grow with the depth.

</details>
