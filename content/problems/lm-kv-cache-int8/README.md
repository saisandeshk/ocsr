---
name: lm-kv-cache-int8
title: A cache in eight bits
tags: [quantization, kv-cache]
difficulty: Intermediate
---

## Statement

In a long conversation, the [stored keys and values](inf-kv-memory-footprint) take more memory than the model. In 8 bits instead of 16, twice as much text fits. The weights of a model can be rounded once, with time to look at all of them. A cache cannot: each token brings new vectors, and they have to be stored at once, before anybody knows how large the next ones will be. So each vector gets a *scale of its own* when it arrives.

Write the class `ByteCache(length, heads, size)` for up to `length` tokens. It holds one vector with `size` numbers for each token and each head.

- `append(v)`: `v` is a float array $(\text{heads}, \text{size})$, the vectors of the next token. For each head, the scale is the largest absolute value of its vector divided by 127, and the numbers are $\text{round}(v / \text{scale})$. If the cache is full, raise an `IndexError`.
- `read()`: the approximate vectors of all tokens so far as `float32`, $(\text{heads}, t, \text{size})$, for $t$ tokens.
- `nbytes`: how many bytes the cache has reserved, for the numbers and the scales together. The numbers are `int8` and the scales `float32`.

### Example

The first token of a text often has a vector that is a hundred times larger than all others. With a scale for each vector, that does not matter to its neighbors.

```python
rng = np.random.default_rng(0)
cache = ByteCache(length=100, heads=2, size=64)
seen = []
for t in range(10):
    v = rng.normal(size=(2, 64)) * (100 if t == 0 else 1)
    cache.append(v)
    seen.append(v)
want = np.stack(seen, axis=1)
print(cache.read().shape, np.abs(cache.read() - want)[:, 1:].max().round(3))
print(cache.nbytes, "bytes, and", 100 * 2 * 64 * 2, "in 16 bits")
```

```text output
(2, 10, 64) 0.015
13600 bytes, and 25600 in 16 bits
```

### Rules

- All memory is reserved at the beginning. `append` allocates nothing that grows with the number of tokens.
- A vector of zeros comes back as zeros, without a warning.
- `v` is not changed, and a later change of `v` does not reach the cache. The same goes for what `read` returns.

### Hints

<details>
<summary>Hint 1: which shapes?</summary>

One array for the numbers with the shape (heads, length, size), one for the scales with (heads, length), and a counter. Which part of both belongs to the tokens so far?

</details>

<details>
<summary>Hint 2: back to floats</summary>

The scales need one more axis at the end, so that each one is stretched over its vector.

</details>

## Theory

### What a scale for each vector costs

A vector of 64 numbers takes 64 bytes, and its scale 4: 68 bytes instead of 128. For vectors with 128 numbers, it is 132 instead of 256. One scale for the whole cache would cost nothing, and a single large vector would take the steps away from all others. That is no rare case: many models put enormous values into the vectors of the very first token, and all later tokens look at it all the time.

### How exact is it?

With the largest absolute value $m$ of a vector, each number is off by at most $\frac{m}{254}$. An attention score is a sum of `size` products, in which the errors have different signs and mostly cancel. The scores then go through a softmax. In practice, 8 bits change the text hardly at all. With 4 bits, one has to be more careful: keys need finer scales than values.

## Explanation

The arrays are made once in their full size, and `append` writes into the next free place. A cache that is rebuilt with `np.concatenate` for each token copies everything each time, and for 1,000 tokens that is half a million vectors.

`read` turns everything back into floats at once, which is good for testing. A fast implementation multiplies in whole numbers and applies the scales at the end, or unpacks piece by piece inside of the attention kernel.

The rounding happens once per vector and is never repeated. Whoever rounds the unpacked vectors again would add a new error each time.

## Afterwards

<details>
<summary>Why does each vector of a cache get its own scale, and not the whole cache one?</summary>

The vectors arrive one after the other and must be stored at once. And a single very large one, often that of the first token, would make the steps too coarse for all others.

</details>

<details>
<summary>How much memory does a cache in 8 bits save against 16 bits, for vectors of 64 numbers?</summary>

Almost half: 64 bytes and 4 for the scale, instead of 128.

</details>
