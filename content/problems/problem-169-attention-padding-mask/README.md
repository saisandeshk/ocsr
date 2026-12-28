---
name: problem-169-attention-padding-mask
title: A row that may look at nothing
tags: [attention, masking, batching]
difficulty: Intermediate
---

## Statement

A model that writes text needs two rules in one mask. No word may look at [later ones](seq-attention-causal-mask), and none may look at the [filler](problem-170-sequence-padding) that makes all texts of a batch equally long. Each rule by itself is one line. Joined, they have a trap. The filler stands in a row of the table too, and with both rules, some rows may look at nothing at all. A softmax over nothing gives `nan`, and one `nan` spreads over the whole batch with the next layer.

- `allowed(real)` takes a boolean array $(B, T)$ that is `True` where a real token stands, and returns the joined mask $(B, T, T)$. Entry $(b, i, j)$ is `True` if token $i$ of text $b$ may look at token $j$: $j \le i$, and token $j$ is real. So that no row is empty, every token may look at itself, even filler.
- `masked_attention(scores, values, real)` takes scores $(B, T, T)$ and values $(B, T, d)$. It hides what is not allowed, applies the softmax and returns the mix of the values for each token, $(B, T, d)$. The rows of filler tokens are all 0 in the result.

### Example

Two texts, the second one filled up on the left. Its first token is filler and looks only at itself. Without that, its row would be empty.

```python
real = np.array([[True, True, True], [False, True, True]])
print(allowed(real)[1].astype(int))
values = np.arange(1.0, 7.0).reshape(2, 3, 1)
print(masked_attention(np.zeros((2, 3, 3)), values, real)[..., 0])
```

```text output
[[1 0 0]
 [0 1 0]
 [0 1 1]]
[[1.  1.5 2. ]
 [0.  5.  5.5]]
```

### Rules

- Filler can stand on the left, on the right, or on both sides.
- What the scores and values say at the places of filler must not matter, even if it is `nan` or infinite.
- The scores of real tokens can be 1,000 apart without an overflow.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two masks of different shapes</summary>

The rule about later words is the same for all texts, $(T, T)$. The one about filler depends on the text and on the token that is looked *at*, so it is $(B, 1, T)$. With `&`, NumPy brings both to $(B, T, T)$.

</details>

<details>
<summary>Hint 2: values that are not numbers</summary>

The weight of a hidden token is 0, but `0 * nan` is `nan`. So the values of filler have to be replaced before they are mixed.

</details>

<details>
<summary>Hint 3: the scores of a filler row</summary>

A row for filler looks at itself only, and its score may be `nan`. Its result is set to 0 at the end anyway. So you can put any number there before the softmax.

</details>

## Theory

### Where the empty rows come from

If the filler stands on the right, every filler token may still look at the real ones before it, and no row is empty. This is what one has in training, and all is well. When the model writes, the filler stands on the left. The first token of a short text has nothing before it but itself, and it is filler. Its row has $-\infty$ everywhere, and the softmax divides 0 by 0.

The `nan` does not stay there. In the next layer, the values of this token are `nan`, and $0 \cdot \text{nan}$ is `nan` again. So a mask with $-\infty$ does not protect the others from it. The whole text is lost, and it began with a token that nobody wanted.

### Why the output of filler does not matter

No real token ever looks at filler. So whatever its row contains, it does not reach the result, as long as it is a number. Setting it to 0 is the cleanest choice: the filler looks the same in every layer.

## Explanation

There are two common ways out. One lets filler look at itself, as here. The other one replaces $-\infty$ by a very large negative number, such as $-10^9$. Then a row with nothing but filler gets even weights and no `nan`. But in half precision, $-10^9$ is itself $-\infty$, and the trap is back.

PyTorch's `scaled_dot_product_attention` gives `nan` for an empty row in some versions and 0 in others. That is one more reason to never let one arise.

A test for any masking: change the numbers at the places of filler to something wild and see whether the results for the real tokens change.

## Afterwards

<details>
<summary>In which case does a mask against later words, joined with one against filler, leave a row empty?</summary>

If the filler stands on the left. The first filler token has nothing before it but itself.

</details>

<details>
<summary>Why does a single nan in attention ruin a whole text, although it is masked?</summary>

A weight of 0 times nan is nan. So the hidden value has to be replaced by a number, and not only be hidden.

</details>
