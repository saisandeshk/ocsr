---
name: research-causal-mask
title: "The causal mask: compare two positions"
tags: [transformers, attention, llm]
difficulty: Beginner
---

## Statement

GPT-3 learns by predicting every token of a text from the tokens before it, all of them at the same time. That works only if no position can see what comes later, or the answer would be in the input. The causal mask says which position may look at which: a query at position $q$ may see the key at position $k$ if $k \le q$.

Write `causal_mask(n, start=0)`. It returns an array of booleans, `True` where looking is allowed. There is a row for every query from position `start` to `n - 1`, and a column for every key from 0 to `n - 1`, so the shape is `(n - start, n)`:

$$M_{ik} = (k \le \text{start} + i)$$

With `start=0` you get the square mask for a whole text. A larger `start` is what a model needs while it writes: the keys of the first `start` tokens are stored already, and only the new tokens ask.

### Example

A text of four tokens. In the second call, the first two are stored, and the last two rows are left.

```python
print(causal_mask(4).astype(int))
print(causal_mask(4, start=2).astype(int))
```

```text output
[[1 0 0 0]
 [1 1 0 0]
 [1 1 1 0]
 [1 1 1 1]]
[[1 1 1 0]
 [1 1 1 1]]
```

### Rules

- The result has the type `bool`.
- Every position sees itself.
- `start` lies between 0 and `n`. For `start=n` the result has the shape `(0, n)`.
- Get it from comparing positions. `np.tril`, `np.triu`, `np.tri` and loops stay out.

### Hints

<details>
<summary>Hint 1: write down the positions</summary>

Which numbers are the positions of the keys? Which are the positions of the queries, when `start` is 2 and `n` is 4? `np.arange` makes both.

</details>

<details>
<summary>Hint 2: every query with every key</summary>

You want a table with a row for each query and a column for each key. Two arrays of shapes `(n - start, 1)` and `(1, n)` broadcast to `(n - start, n)`. See [broadcasting](dl-tensor-broadcasting-rules).

</details>

<details>
<summary>Hint 3: a comparison is an array too</summary>

`a <= b` on two arrays gives an array of booleans, and it broadcasts like `a + b` does. You need no array of ones that is filled in afterwards.

</details>

## Explanation

The rule compares two numbers, so the code does too. The positions of the queries become a column, the positions of the keys a row, and `<=` gives the whole table at once.

A triangle is what this looks like when queries and keys are the same positions. If you think of the triangle first, you reach for `np.tril(np.ones((n - start, n)))`, and for `start > 0` that is wrong: its diagonal begins at the first key, although the first query already stands at position `start`. The new token would see one stored token and none of the others. Nothing fails, because the shape is right.

In a real model the mask is applied to the scores before the softmax, where `False` turns into `-inf`. `torch.nn.functional.scaled_dot_product_attention` takes a mask of booleans with the same meaning, `True` for allowed. `torch.nn.MultiheadAttention` has it the other way round: in its `attn_mask`, `True` means hidden. Look it up each time you pass one.

### Complexity

- Time and space: $O((n - \text{start}) \cdot n)$, one comparison for each pair.

## Afterwards

<details>
<summary>Why does a language model need a causal mask while it trains?</summary>

It predicts the next token at every position at once. Without the mask, a position could look at the token that it should predict.

</details>

<details>
<summary>A model writes one token at a time and stores the old keys. What does the mask of the new token look like?</summary>

One row, `True` everywhere: all stored positions and its own. Nothing comes after it yet.

</details>

<details>
<summary>Why is the lower triangle of an array of shape `(m, n)` wrong for the last `m` queries?</summary>

Its diagonal begins at key 0, but the first of these queries stands at position `n - m`. The diagonal has to be moved by that much.

</details>
