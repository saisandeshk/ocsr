---
name: txf-block-stack-blocks
title: "A stack of blocks, and how it starts"
tags: [transformers, llm, initialization]
difficulty: Intermediate
---

## Statement

The body of a language model is a loop: the result of one block is the input of the next. The loop is short. What needs thought are the weights that it starts with. Every block adds something to the vectors twice, so after many blocks they are the sum of many terms and too large. GPT-2 makes the terms smaller, the more blocks there are.

**The loop.** `stack_transformer_blocks(x, num_heads, blocks_params, mask=None, eps=1e-5)` sends `x`, `(B, T, d)`, through one block after another. `blocks_params` is a list with a dictionary for each block. [`transformer_block_forward`](txf-block-assemble-full-block) is there for you and takes such a dictionary as `**params`.

**The start.** `init_blocks(rng, num_layers, d_model, d_ff, std=0.02)` makes this list, with fresh arrays for every block:

| names | shape | start |
|---|---|---|
| `ffn_weight1` | `(d_ff, d_model)` | normal, `std` |
| `weight_o` | `(d_model, d_model)` | normal, `std / sqrt(2 * num_layers)` |
| `ffn_weight2` | `(d_model, d_ff)` | normal, `std / sqrt(2 * num_layers)` |
| `bias_o`, `ffn_bias2` | `(d_model,)` | 0 |
| `ffn_bias1` | `(d_ff,)` | 0 |
| `gamma1`, `gamma2` | `(d_model,)` | 1 |
| `beta1`, `beta2` | `(d_model,)` | 0 |

The smaller start is for the two weights whose results are added to the vectors.

### Example

Eight blocks, so the two weights start at 0.02 / 4 = 0.005. The vectors go through all of them and keep their shape.

```python
rng = np.random.default_rng(0)
blocks = init_blocks(rng, num_layers=8, d_model=64, d_ff=256)
for name in ("ffn_weight1", "ffn_weight2", "weight_o"):
    print(name, blocks[0][name].shape, blocks[0][name].std().round(4))
x = rng.normal(size=(2, 10, 64))
print(stack_transformer_blocks(x, 4, blocks).shape)
```

```text output
ffn_weight1 (256, 64) 0.0199
ffn_weight2 (64, 256) 0.005
weight_o (64, 64) 0.005
(2, 10, 64)
```

### Rules

- The first dictionary of the list is for the first block. With an empty list, `x` comes back as it is.
- `mask` and `eps` go to every block.
- No two blocks share an array, or one step of training would change both.
- `rng` is a generator from `np.random.default_rng`. All chance comes from it.
- `x` stays as it was.

### Hints

<details>
<summary>Hint 1: the loop</summary>

One name is enough for the vectors on their way. What does it hold after the first round of the loop?

</details>

<details>
<summary>Hint 2: how many terms</summary>

How often does a single block add something? And a stack of `num_layers` blocks?

</details>

<details>
<summary>Hint 3: a list of different dictionaries</summary>

`[params] * 8` is a list with the same dictionary eight times. Where does the code that makes the arrays have to stand, so that it runs once for each block?

</details>

## Theory

### Where the square root comes from

Each block adds two terms, so $N$ blocks add $2N$ of them. At the start they are independent, and their variances add up. If each term has the variance $s^2$,

$$\operatorname{Var}\Bigl(\sum_{i=1}^{2N} t_i\Bigr) = 2N\, s^2$$

The sum is $\sqrt{2N}$ times as large as one term. If each term starts smaller by the factor $1 / \sqrt{2N}$, the sum is as large as one term, whatever $N$ is. A term is proportional to the weight that makes it, so it is enough to make that weight smaller.

## Explanation

`transformer_block_forward(x, num_heads, mask=mask, eps=eps, **params)` spreads the dictionary over the arguments by name. A name that is missing or misspelled is an error right away, which a list of ten arrays in the right order would not give you.

Only `weight_o` and `ffn_weight2` get the smaller start. They are the last layers of the two branches, so they decide how much is added to the line. `ffn_weight1` lies inside a branch behind a norm, and there the size does not pile up.

Many people write `[block] * num_layers`. All blocks then hold the same arrays, and the model has the depth of eight blocks and the weights of one. Some models do that on purpose, to save memory.

In GPT-2 this rule reads "scale by $1/\sqrt{N}$, where $N$ is the number of residual layers". Its $N$ counts the additions and not the blocks. The factor 2 gets lost, and nobody notices, because the model learns with either.

## Afterwards

<details>
<summary>Why do some weights of a deep transformer start smaller than others?</summary>

They are the last layers of the branches, whose results are all added to the same vectors. With $2N$ terms the sum grows like $\sqrt{2N}$, so each term starts smaller by this factor.

</details>

<details>
<summary>What is wrong with `[make_block()] * 12` for the weights of a model?</summary>

It makes one block and lists it twelve times. All layers then share their weights.

</details>
