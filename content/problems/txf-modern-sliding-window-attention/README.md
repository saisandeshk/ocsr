---
name: txf-modern-sliding-window-attention
title: "A window, and how far a stack of them sees"
tags: [transformers, attention, llm]
difficulty: Intermediate
---

## Statement

If every word looks at every earlier one, a text of twice the length costs four times as much. Mistral 7B lets a word look only at a window: itself and the words right before it. That sounds as if it would forget the beginning of a text. But the words in the window have looked back themselves, one layer earlier. With each layer, the view reaches further.

**The mask.** `build_sliding_window_mask(seq_len, window_size)` returns `(seq_len, seq_len)`, to be added to the scores. Position $i$ sees the `window_size` positions that end with itself:

$$M_{ij} = \begin{cases} 0 & i - \text{window\_size} < j \le i \\ -\infty & \text{otherwise} \end{cases}$$

**Its use.** `sliding_window_attention(query, key, value, window_size)` returns `(output, weights)` as [attention](seq-attention-scaled-dot-product) does, which is there for you. Query, key and value have the same number of positions.

**The reach.** `reach(window_size, num_layers)` says how many positions can have an influence on one output of a stack, itself included, in a text that is long enough.

### Example

A window of 2: every word sees itself and one more. After three such layers, four words can have had an influence. The last line is Mistral 7B, with a window of 4096 and 32 layers.

```python
print(build_sliding_window_mask(4, 2))
print(reach(2, 1), reach(2, 3))
print(reach(4096, 32))
```

```text output
[[  0. -inf -inf -inf]
 [  0.   0. -inf -inf]
 [-inf   0.   0. -inf]
 [-inf -inf   0.   0.]]
2 4
131041
```

### Rules

- The window counts the position itself. With `window_size=1` a word sees only itself.
- At the start of a text there are fewer words to see.
- A window as long as the text, or longer, gives the ordinary causal mask.
- `reach` returns an `int`. Without a layer it is 1.

### Hints

<details>
<summary>Hint 1: a table of distances</summary>

How far back lies position $j$, seen from $i$? Build the table of all these distances first. Which of them are allowed?

</details>

<details>
<summary>Hint 2: two conditions</summary>

One keeps the future out and one the far past. In NumPy, two conditions on arrays are joined with `&`, each in brackets.

</details>

<details>
<summary>Hint 3: one layer more</summary>

Draw it for a window of 3. The first word that you see looks back too. How many new words does a second layer bring, 3 or 2?

</details>

## Theory

### How the view grows

With one layer, an output depends on `w` positions: itself and `w - 1` before it. In the next layer it looks at `w` outputs, and the oldest of them reaches `w - 1` positions further back. So each layer adds `w - 1`:

$$\text{reach} = L (w - 1) + 1$$

It is the same count as for [a stack of convolutions](vision-cnn-stack-blocks). For 4096 and 32 it is about 131 000 words, the number that the paper on Mistral gives.

## Explanation

The distance `i - j` is 0 for a word itself, positive for earlier words and negative for later ones. The window allows the distances from 0 to `window_size - 1`. If you write `<=` in place of `<`, the window is one word too long, and the mask looks right at first sight.

What has an influence is not what is remembered. News from the first word has to be passed on by every layer in between, and each of them mixes it with the rest of its window. In practice, a word at the end of the reach leaves hardly a trace.

The mask as written here saves nothing: all scores are computed, and most are thrown away. A real program computes only the scores in the window, and while it writes, it keeps only the last `window_size` keys and values. The cost then grows with the length and not with its square, and the store stays the same size however long the text gets.

## Afterwards

<details>
<summary>How far can a stack of 32 layers see with a window of 4096?</summary>

$32 \cdot 4095 + 1$, about 131 000 positions. Each layer reaches `window_size - 1` positions further back.

</details>

<details>
<summary>What does a window save while a model writes?</summary>

Only the last `window_size` keys and values have to be kept, and each new word meets only these. Both stay the same for any length of the text.

</details>
