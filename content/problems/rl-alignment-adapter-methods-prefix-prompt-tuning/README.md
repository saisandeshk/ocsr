---
name: rl-alignment-adapter-methods-prefix-prompt-tuning
title: "Learned words in front of the text"
tags: [fine-tuning, attention, llm]
difficulty: Intermediate
---

## Statement

You can steer a model by writing an instruction in front of the text. The words of an instruction are vectors, and vectors can be learned. So freeze the whole model, put a few free vectors in front, and train only these. They need not be the vectors of any real word.

**Prompt tuning** does this once, at the input. `prompt_tuning_augment(input_embeddings, soft_prompt_embeddings)` puts the learned vectors `(P, d)` in front of the text `(T, d)` and returns `(P + T, d)`.

**Prefix tuning** does it in every layer, and only for attention. `prefix_tuning_augment(key, value, prefix_keys, prefix_values)` puts `P` learned keys and values in front of those of the text, `(T, d_k)` and `(T, d_v)`. It returns `(key, value)` with `P + T` rows each. The queries stay as they are, so the output has `T` rows as before.

```text
queries (T)     keys and values (P + T)
                p p | a b c d
   a            x x | x . . .
   b            x x | x x . .        everybody sees the prefix
   c            x x | x x x .
   d            x x | x x x x
```

**The mask** has to grow with the keys. `extend_mask(mask, prefix_len)` takes a mask `(T, T)` with 0 and `-inf`, to be added to the scores, and returns `(T, P + T)`, in which every word sees the whole prefix.

**What is trained:**
- `count_trainable_parameters_prompt_tuning(prompt_len, hidden_dim)`
- `count_trainable_parameters_prefix_tuning(num_layers, prefix_len, hidden_dim)`, with keys and values of `hidden_dim` numbers in each layer

### Example

An attention in which every word copies itself. One learned key that fits everybody, and its value goes into every output. No weight of the layer has changed. `scaled_dot_product_attention` is there for you.

```python
q = k = 5.0 * np.eye(3)
v = np.array([[1.0], [2], [3]])
print(scaled_dot_product_attention(q, k, v)[0].round(2).ravel())
prefix_k, prefix_v = np.full((1, 3), 5.0), np.array([[9.0]])
k2, v2 = prefix_tuning_augment(k, v, prefix_k, prefix_v)
print(scaled_dot_product_attention(q, k2, v2)[0].round(2).ravel())
print(extend_mask(np.array([[0, -np.inf], [0, 0]]), 2))
```

```text output
[1. 2. 3.]
[5.  5.5 6. ]
[[  0.   0.   0. -inf]
 [  0.   0.   0.   0.]]
```

### Rules

- The learned part always stands in front, in its given order.
- With a prefix of length 0, everything stays as it was.
- The arrays that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: along which axis</summary>

The text gets longer, and the vectors do not. Which axis is that in `(T, d)`?

</details>

<details>
<summary>Hint 2: rows and columns of a mask</summary>

A row of the mask belongs to a query, a column to a key. Only one of the two numbers has grown.

</details>

<details>
<summary>Hint 3: what allows</summary>

This mask is added to the scores. Which number leaves a score as it is?

</details>

## Explanation

If you forget the mask, the shapes no longer fit, and you notice. If you add the new columns on the right side, everything fits, and the first word sees the text of the third.

Prompt tuning learns very little: 20 vectors of 768 numbers are 15 360 in all. The effect on the later layers is indirect, since it has to pass through all of them. Prefix tuning speaks in every layer and has as many times more numbers, twice over, for keys and values.

For prompt tuning the output has `P + T` rows, and the first `P` belong to no word. They have to be cut off before the loss is computed. In prefix tuning the queries are those of the text alone, so nothing has to be cut.

Both take a part of the context away from the text, in each layer. That is one reason why [LoRA](rl-alignment-lora-low-rank-adapters), which changes the weights instead, is used more often today.

## Afterwards

<details>
<summary>What is the difference between prompt tuning and prefix tuning?</summary>

Prompt tuning learns vectors in front of the input, once. Prefix tuning learns keys and values in front of those of every layer.

</details>

<details>
<summary>What shape does the mask have when keys and values have a prefix?</summary>

`(T, P + T)`. There are still `T` queries, and the first `P` columns are open for all of them.

</details>
