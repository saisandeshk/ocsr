---
name: research-llama-hidden-dim
title: As wide as the budget allows
tags: [transformers, counting, search]
difficulty: Intermediate
---

## Statement

"Give me a model with 125 million weights." Somebody has to turn this sentence into a width, a number of blocks and a number of heads. The size of a model has steps: the width has to be a multiple of the number of heads, and chips like multiples of 64 or 256. So one looks for the largest model that stays within the budget.

A model in the style of Llama, with the width $d$, $L$ blocks and $V$ tokens in its dictionary, has these weights. The table of word vectors is used for the output too.

| part | weights |
| --- | --- |
| word vectors | $V d$ |
| attention, in each block | $4 d^2$ |
| feed-forward, in each block | $3 d h$ |
| norms: two in each block, one at the end | $(2L + 1)\, d$ |

The inner width $h$ is two thirds of $4d$, cut to a whole number, and then rounded up to a multiple of 256.

- `inner_width(width, step=256)` returns $h$.
- `count(width, blocks, vocab)` returns the number of weights.
- `widest(budget, blocks, vocab, step=64)` returns the largest width that is a multiple of `step` and whose model has at most `budget` weights. If even the smallest one is too large, return 0.

### Example

The same budget, spent on more and more blocks.

```python
for blocks in (4, 12, 32, 80):
    d = widest(125_000_000, blocks, vocab=32_000)
    size = f"{count(d, blocks, 32_000):,}"
    print(f"{blocks:2} blocks: width {d:4}, inner {inner_width(d):4}, {size}")
```

```text output
 4 blocks: width 1280, inner 3584, 122,236,160
12 blocks: width  768, inner 2048, 109,529,856
32 blocks: width  448, inner 1280, 95,105,472
80 blocks: width  320, inner 1024, 121,702,720
```

### Rules

- All results are of type `int`. Use whole numbers only, since the counts can go beyond $2^{53}$.
- `budget` can be a trillion. Then the width is in the ten thousands, and a search through all multiples is still fine.

### Hints

<details>
<summary>Hint 1: rounding up without floats</summary>

`-(-a // b)` divides and rounds up. What do you multiply it with to get the next multiple of `b`?

</details>

<details>
<summary>Hint 2: how to search</summary>

A wider model always has more weights. So the first width that is too large ends the search. If you want it faster: double the width until it is too large, and halve the gap from there.

</details>

## Theory

### Why two thirds of four

The first transformers had an inner width of $4d$ and two matrices, $2 \cdot 4d \cdot d = 8 d^2$ weights. A [gate](txf-block-swiglu-ffn) adds a third matrix. To keep the $8 d^2$, one needs $3 h d = 8 d^2$, so $h = \frac83 d$, two thirds of $4d$. For $d = 4096$, that is 10,922, and the next multiple of 256 is 11,008. You can find this strange number in the configuration of Llama 2.

### Wide or deep?

The weights of a block grow with $d^2$, so with twice the budget a model gets only 1.4 times as wide. Four times as many blocks halve the width. Within wide limits, both give a model of about the same quality. Very deep and narrow ones are hard to train and slow, because the blocks have to wait for each other. A common rule of thumb is a width of 30 to 130 times the number of blocks.

## Explanation

The rounding makes the count jump. From one width to the next, $h$ sometimes stays the same and sometimes grows by 256. The count still rises with every step, because all other parts do, and that is what the search needs.

In small models, the table of word vectors is a large part: with 32,000 tokens and a width of 768, it takes 25 million weights, a fifth of the budget. So small models should have small dictionaries.

With the number of weights, the other numbers follow. For the best use of a [budget of operations](research-chinchilla-optimal-tokens), one first asks how large the model should be, and then comes here.

## Afterwards

<details>
<summary>Why does the feed-forward layer of Llama have an inner width of 8/3 d instead of 4d?</summary>

It has a third matrix, the gate. With 8/3 d, three matrices have as many weights as two had with 4d.

</details>

<details>
<summary>A model gets four times as many blocks and keeps its number of weights. What happens to its width?</summary>

It is about halved, since the weights of a block grow with the square of the width.

</details>
