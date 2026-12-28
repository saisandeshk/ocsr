---
name: research-llama-swiglu
title: The same weights under other names
tags: [transformers, conversion, strings]
difficulty: Intermediate
---

## Statement

You have written a transformer, and you want to load the weights of a real model into it. They come as a dict from names to arrays. The model has the same matrices as yours, but nobody agrees on names: what is `layers.3.feed_forward.w1.weight` for one is `model.layers.3.mlp.gate_proj.weight` for the other. Some programs store a matrix the other way round, and some join three matrices into one. So one writes a translation, and it has to be strict. A weight that is forgotten stays random, and the model writes nonsense without any error.

Write `translate(weights, rules)`. `rules` is a list of tuples `(old, new, change)`:

- `old` is a name in which `{}` stands for the number of the layer, for example `"layers.{}.feed_forward.w1.weight"`. A name without `{}` stands for itself.
- `new` is the new name, with `{}` for the same number. If it is a *list* of names, the array is cut into equal parts along its first axis, one for each name.
- `change` is `None`, or a function that is applied to the array first, such as `np.transpose`.

Return the new dict. If a name fits no rule, or a rule has not been used at all, raise a `ValueError` whose text contains the name, or the `old` of the rule. The same goes for a new name that would be given twice.

### Example

Queries, keys and values are joined in the old model. The feed-forward layer has a gate.

```python
rules = [
    ("tok.weight", "embed.weight", None),
    ("h.{}.qkv", ["blocks.{}.q", "blocks.{}.k", "blocks.{}.v"], None),
    ("h.{}.w1", "blocks.{}.gate", np.transpose),
]
weights = {"tok.weight": np.zeros((9, 4))}
for i in range(2):
    weights |= {f"h.{i}.qkv": np.zeros((12, 4)), f"h.{i}.w1": np.zeros((4, 8))}
for name, array in translate(weights, rules).items():
    print(name, array.shape)
try:
    translate(weights | {"h.1.w9": np.zeros(3)}, rules)
except ValueError as e:
    print("ValueError:", e)
```

```text output
embed.weight (9, 4)
blocks.0.q (4, 4)
blocks.0.k (4, 4)
blocks.0.v (4, 4)
blocks.0.gate (8, 4)
blocks.1.q (4, 4)
blocks.1.k (4, 4)
blocks.1.v (4, 4)
blocks.1.gate (8, 4)
ValueError: no rule for h.1.w9
```

### Rules

- `{}` stands for one or more digits and occurs at most once in `old`. All other signs in it mean themselves, also a point.
- The new names come in the order of the old ones, and the parts of a cut array in the order of the list.
- `change` is applied before the array is cut. The first axis can always be divided evenly.
- Neither the dict nor its arrays are changed.

### Hints

<details>
<summary>Hint 1: from a rule to a pattern</summary>

`re.escape` makes a text harmless for a regular expression: a point then means a point. What has to stand where the `{}` was, so that the number can be read out?

</details>

<details>
<summary>Hint 2: the whole name</summary>

`re.match` is content if the beginning fits. Then `h.1.w1` would also fit a name like `h.1.w10`. Which function wants the whole text?

</details>

<details>
<summary>Hint 3: what was used</summary>

Collect the rules that have fitted at least once. At the end, compare them with all rules.

</details>

## Theory

### Why it has to be strict in both directions

A name that fits no rule is a weight that you do not know. Perhaps the model has a part that your program lacks, and without it the numbers are wrong. A rule that was never used means that something is missing in the file, or that a name has a typing error. In both cases, some matrix keeps its random numbers.

A network with one random matrix does not crash. It gives a loss of 7 in place of 2, and one searches for days in the wrong place. Three lines of checks save them.

### The gate has three names

The feed-forward layer of Llama is $W_2\,(\text{SiLU}(W_1 x) \odot W_3 x)$. In the original program, `w1` is the gate, `w3` the way up and `w2` the way down. In other programs they are called `gate_proj`, `up_proj` and `down_proj`. Two of the three have the same shape. If they are mixed up, everything fits, and nothing works.

## Explanation

GPT-2 is the usual example for `np.transpose`: its layers are stored as $(\text{in}, \text{out})$, while a linear layer in PyTorch is $(\text{out}, \text{in})$. For a square matrix, the shape does not tell. That is why one should not guess from shapes but know the program that wrote the file.

`load_state_dict(strict=True)` in PyTorch checks the same two things, unknown and missing names, and also the shapes. Many scripts on the web use `strict=False` to silence it. That is a decision one should be able to give a reason for.

Names are only half of the way. The [order of the numbers](research-rope-rotate) within a matrix can differ too. The last test is always the same: the same text in both programs, and the same scores up to rounding.

## Afterwards

<details>
<summary>What must a program check when it loads the weights of another model under new names?</summary>

That every weight in the file was used, and that every weight of the model was set. Otherwise some matrix stays random, and no error says so.

</details>

<details>
<summary>All names are translated and all shapes fit. What can still be wrong?</summary>

A square matrix can be stored the other way round, two matrices of the same shape can be swapped, or the numbers within one can have another order. Only comparing the outputs shows it.

</details>
