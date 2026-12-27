---
name: txf-block-swiglu-ffn
title: "SwiGLU: a gate, for the same number of weights"
tags: [transformers, llm]
difficulty: Intermediate
---

## Statement

The [feed-forward layer](txf-block-feedforward-sublayer) of the first transformers has one way through its hidden layer. Llama and most models after it use two: one computes values, and the other computes for each value how much of it gets through. This is a gate, and the network learns when to open it.

**The layer.** `swiglu_ffn(x, weight_gate, weight_up, weight_down)` computes, without any bias,

$$y = \bigl(\operatorname{SiLU}(x W_g^\top) \odot (x W_u^\top)\bigr)\, W_d^\top$$

where $\odot$ multiplies element by element. `x` and the result are `(..., d)`, `weight_gate` and `weight_up` are `(h, d)`, and `weight_down` is `(d, h)`. `linear_forward(x, weight, bias)` takes `None` for no bias, and `swish_forward` is the SiLU.

**Its width.** Three matrices instead of two would make the layer larger by half. To keep the number of weights, the hidden layer gets narrower. `swiglu_width(d_model, multiple_of=256)` returns the width that Llama uses: solve

$$3 \cdot h \cdot d = 2 \cdot 4d \cdot d$$

for $h$, cut it to a whole number, and round up to the next multiple of `multiple_of`, since processors like round numbers.

### Example

One word and a hidden layer of two, with the values 0.3 and -0.3. The first gate is open and stands at 10, so 3 comes out. The second is shut and leaves almost nothing. The last two lines are the widths of Llama with 7 and with 13 billion parameters.

```python
x = np.array([[1.0, 3.0]])
gate = np.array([[10.0, 0.0], [-10.0, 0.0]])
up = np.array([[0.0, 0.1], [0.0, -0.1]])
print(swiglu_ffn(x, gate, up, np.eye(2)).round(3))
print(swiglu_width(4096))
print(swiglu_width(5120))
```

```text output
[[3. 0.]]
11008
13824
```

### Rules

- The gate and the values have a matrix each. Only the gate goes through the SiLU.
- A width that is a multiple already stays: `swiglu_width(384)` is 1024.
- `swiglu_width` returns an `int`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two ways, then one</summary>

Both ways begin at `x` and end with the shape `(..., h)`. Compute them one after the other and give each a name. What brings them together?

</details>

<details>
<summary>Hint 2: the equation</summary>

One $d$ on each side cancels. What is $h$ for `d = 4096`, before anything is rounded?

</details>

<details>
<summary>Hint 3: rounding up with whole numbers</summary>

`a // b` rounds down. How often does `multiple_of` fit into $h$, if a rest counts as one more? Try your formula with 1024 and 256, where nothing is left over.

</details>

## Explanation

The gate and the values start from the same `x`, but with different matrices, so one learns what to say and the other when to say it. The product makes the layer able to multiply two properties of a word, which a layer with a single way can only imitate.

SiLU is not a gate between 0 and 1. For a large positive input it grows like the input itself, so the "gate" can also amplify. The first gated layers used a sigmoid there. The paper that compared the variants found this one to work a little better, and says openly that it has no explanation.

The width is $8d/3$, a little less than $3d$ instead of $4d$. For 4096 that is 10922, and the next multiple of 256 is 11008, the number you find in the files of Llama 7B as `intermediate_size`. When you load such a model and the shapes do not fit, compute this number first.

`-(-a // b)` rounds up with whole numbers alone. `math.ceil(a / b)` goes through a float and does the same for numbers of this size.

## Afterwards

<details>
<summary>What does SwiGLU multiply, element by element?</summary>

The output of a linear layer with the SiLU of another linear layer. The second one acts as a gate for the first.

</details>

<details>
<summary>Why is the hidden layer of SwiGLU $8d/3$ wide and not $4d$?</summary>

It has three matrices instead of two. With two thirds of the width, the number of weights stays the same.

</details>
