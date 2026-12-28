---
name: inf-quant-int4-groupwise
title: Two weights in one byte
tags: [quantization, bits]
difficulty: Intermediate
---

## Statement

With 4 bits per weight, a model of 7 billion weights fits on a phone. Four bits hold only the whole numbers from $-7$ to 7, so one [scale for a whole row](inf-quant-per-channel) is too coarse: a single large weight makes all its neighbors vanish. The common format gives a scale to every *group* of 32 weights. And since memory has no half bytes, two weights share one.

Write

- `squeeze(W, size)`: `W` is a float table $(M, N)$, where $N$ is a multiple of `size` and `size` is even. For each group of `size` neighbors in a row, the scale is the largest absolute value divided by 7, and $q = \text{round}(w / \text{scale})$. Return the pair of the packed weights, a `uint8` array $(M, N/2)$, and the scales, $(M, N/\text{size})$. In byte $j$, the lower four bits hold $q_{2j} + 8$, and the upper four $q_{2j+1} + 8$.
- `unpack(packed, scales)`: the approximate weights as floats, $(M, N)$.

### Example

```python
W = np.array([[0.7, -0.1, 0.35, 0.0, 70.0, -20.0, 5.0, 0.4]])
packed, scales = squeeze(W, size=4)
print([f"{b:08b}" for b in packed[0]], scales.round(3))
print(unpack(packed, scales).round(2))
print(packed.nbytes, "bytes for", W.size, "weights")
```

```text output
['01111111', '10001100', '01101111', '10001000'] [[ 0.1 10. ]]
[[  0.7  -0.1   0.4   0.   70.  -20.    0.    0. ]]
4 bytes for 8 weights
```

The 70 in the second group ruins its neighbors 5 and 0.4. The first group does not notice.

### Rules

- Round with `np.rint`, which rounds halves to the even number.
- A group of zeros has the scale 0, comes back as zeros, and gives no warning.
- `size` need not be given to `unpack`: the two shapes tell it. `W` is not changed.

### Hints

<details>
<summary>Hint 1: groups as an axis</summary>

`W.reshape(M, -1, size)` puts each group on an axis of its own. A maximum along this axis gives one number per group.

</details>

<details>
<summary>Hint 2: into one byte and out again</summary>

$q + 8$ lies between 1 and 15, so it fits into four bits. `low | high << 4` puts two of them together. `byte & 15` and `byte >> 4` take them apart.

</details>

## Theory

### How many bits is it really?

With groups of $G$ weights and a scale of 16 bits for each group, a weight costs

$$4 + \frac{16}{G} \text{ bits}$$

For $G = 32$, that is 4.5 bits, and for a group of 8 already 6. Small groups are more exact and cost more. Around 32, most models lose hardly any quality, and 7 billion weights take 3.9 gigabytes instead of 14 in 16 bits.

### Why it is also faster

A language model that writes one token at a time reads *all* its weights for each token, and the arithmetic is waiting for the memory. A quarter of the bytes means nearly four times as many tokens per second, although every weight has to be unpacked first. The unpacking happens next to the arithmetic, and that is cheap.

## Explanation

The range is $-7$ to 7, although four bits could hold $-8$ too. A range that is the same on both sides needs no second number for a shift.

The `+ 8` turns negative numbers into positive ones. Without it, the sign bits of the lower half would run over into the upper one.

This is close to the format Q4_0 of llama.cpp, which has groups of 32 weights with one scale each and keeps the scale right beside them, so that one read brings both.

## Afterwards

<details>
<summary>Why does each group of 32 weights get its own scale in 4 bits?</summary>

Four bits hold only 15 steps. With one scale for a whole row, a single large weight makes the steps so coarse that small ones become 0. In small groups, it only spoils its own neighbors.

</details>

<details>
<summary>How many bits does a weight take with groups of 32 and scales of 16 bits?</summary>

4.5: four for itself and 16/32 for its share of the scale.

</details>
