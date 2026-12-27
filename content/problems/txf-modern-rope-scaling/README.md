---
name: txf-modern-rope-scaling
title: "A longer context: turn the clocks slower"
tags: [transformers, positional-encoding, llm]
difficulty: Advanced
---

## Statement

[RoPE](seq-embeddings-rope) turns each pair of numbers in a word by an angle: the position times the speed of the pair. A model that was trained on 8000 words has never seen the angles of position 30 000, and there it fails. Two short formulas let it read further without starting the training again. Both turn the pairs more slowly.

For a vector of `dim` numbers there are `dim / 2` pairs. Pair $k$ has the speed

$$f_k = b^{-2k/\text{dim}} \qquad b = 10000 \qquad k = 0, 1, \dots, \tfrac{\text{dim}}{2} - 1$$

Let the text get $s$ times as long. Both functions return the angles, shape `(seq_len, dim / 2)`, one row for each position.

**All speeds alike.** `compute_rope_angles_scaled(seq_len, dim, scale_factor)` divides every angle by $s$. So the far end of the long text gets the angles of the far end that the model knows.

**The slow ones only.** `compute_rope_angles_ntk(seq_len, dim, scale_factor)` leaves the positions as they are and takes a larger base:

$$b' = b \cdot s^{\,\text{dim} / (\text{dim} - 2)}$$

`compute_rope_angles(seq_len, dim)`, without any scaling, is there for you.

### Example

For $s = 4$: by which factor does each pair turn slower? The first function slows all of them down to a quarter. With the second, the fastest pair keeps its speed, the slowest gets exactly a quarter, and the others lie in between.

```python
plain = compute_rope_angles(2, 8)[1]
print((compute_rope_angles_scaled(2, 8, 4)[1] / plain).round(3))
print((compute_rope_angles_ntk(2, 8, 4)[1] / plain).round(3))
```

```text output
[0.25 0.25 0.25 0.25]
[1.    0.63  0.397 0.25 ]
```

### Rules

- `scale_factor` may be a fraction such as 1.5. With 1 both functions return the plain angles.
- `dim` is even, and at least 4 for the second function.

### Hints

<details>
<summary>Hint 1: the first one</summary>

An angle is position times speed. If the whole table is to shrink by $s$, what do you do with the plain table?

</details>

<details>
<summary>Hint 2: the second one</summary>

Only the base is new. Write the speeds with $b'$ in place of $b$, and multiply them with the positions as before.

</details>

<details>
<summary>Hint 3: a table from two lists</summary>

Positions `(seq_len,)` and speeds `(dim / 2,)` have to give a table `(seq_len, dim / 2)`. Which of the two needs another axis, and where?

</details>

## Theory

### Which angles are new to a model

A fast pair goes round the circle many times within the texts of the training. The model has seen it at every angle, and a longer text brings none that is new. The slowest pair turns so slowly that it covers only a part of the circle. There, a longer text leads to angles that the model has never met.

So the slow pairs have to be slowed down, and the fast ones do not. The fast ones are also those that tell neighbors apart. If they are slowed down as well, two words next to each other differ by a quarter of the angle that the model is used to.

### Where the odd exponent comes from

Insert $b'$ into the speed of pair $k$:

$$f'_k = \left(b \cdot s^{\text{dim}/(\text{dim}-2)}\right)^{-2k/\text{dim}} = f_k \cdot s^{-2k/(\text{dim}-2)}$$

For the first pair, $k = 0$, the extra factor is 1. For the last one, $2k = \text{dim} - 2$, and it is $1/s$. The exponent is chosen so that the two ends come out exactly like this.

## Explanation

Dividing the positions or dividing the angles is the same thing, so the first function is one line. It is known as position interpolation: the long text is squeezed into the known range. It needs a short training afterwards, because all small distances have changed.

The second one, the NTK-aware scaling, works to some degree without any training, since the small distances are nearly what they were. Later formulas go on from there and choose which pairs to slow down. Llama 3.1 uses such a rule: fast pairs stay, slow ones are divided by 8, and in between there is a gradual change.

What stays in each case is the point of RoPE: the product of a query and a key depends only on their distance. Each pair still turns at a constant speed.

## Afterwards

<details>
<summary>Why does a model with RoPE fail beyond the length of its training?</summary>

The slowly turning pairs reach angles there that it has never seen. The fast ones have been round the whole circle already.

</details>

<details>
<summary>What is the disadvantage of dividing all positions by the same number?</summary>

Neighbors come closer together than in training, also in the fast pairs that tell them apart. So the model needs some more training.

</details>

<details>
<summary>What does a larger base do to the speeds?</summary>

It slows the slow pairs down most and leaves the fastest one as it is.

</details>
