---
name: txf-modern-attention-sinks
title: "Attention sinks: keep the first words"
tags: [transformers, attention, inference]
difficulty: Intermediate
---

## Statement

A chat may run for days, but the store of keys and values has a fixed size. A [window](txf-modern-sliding-window-attention) that drops the oldest words looks like the answer. With a model that was trained without one, the text falls apart at the moment when the very first words leave the window. Not because they meant much: the model had learned to put the attention that it has no use for on them. They are its sinks. Keep the first few words for good, 4 are enough, and the same model runs on without end.

**The mask.** `attention_sink_mask(seq_len, window_size, num_sink_tokens)` returns `(seq_len, seq_len)`, to be added to the scores. Position $i$ sees the `window_size` positions that end with itself, and the first `num_sink_tokens` positions, as far as they are not later than itself.

**The store.** `cache_positions(t, window_size, num_sink_tokens)` says which positions have to be in the store when position `t` looks, itself included: a one-dimensional array of whole numbers, in ascending order.

`build_sliding_window_mask` is there for you.

### Example

A window of 3 and one sink. In the store of position 9 there are the first word and the last three. Position 2 is so early that the window still holds everything.

```python
print(attention_sink_mask(6, 3, 1))
print(cache_positions(9, 3, 1), cache_positions(2, 3, 1))
```

```text output
[[  0. -inf -inf -inf -inf -inf]
 [  0.   0. -inf -inf -inf -inf]
 [  0.   0.   0. -inf -inf -inf]
 [  0.   0.   0.   0. -inf -inf]
 [  0. -inf   0.   0.   0. -inf]
 [  0. -inf -inf   0.   0.   0.]]
[0 7 8 9] [0 1 2]
```

### Rules

- A sink that lies in the future stays hidden, like every later word.
- At the start of a text, sinks and window overlap. No position appears twice in the store.
- Without sinks, the mask is that of the window alone.
- The store never has more than `num_sink_tokens + window_size` entries, however large `t` gets. So `cache_positions` must not build a table for the whole text: `t` can be a billion.

### Hints

<details>
<summary>Hint 1: a reason more to be allowed</summary>

You have the mask of the window. Which cells open in addition? They have to satisfy two conditions. One is about the column alone, the other about row and column.

</details>

<details>
<summary>Hint 2: two pieces</summary>

The store is a piece at the beginning and a piece at the end. Where does each of them start and stop, for a late `t`?

</details>

<details>
<summary>Hint 3: when the pieces meet</summary>

For an early `t` the window reaches into the sinks, or even past the start of the text. From which position on does the window bring something that is not there yet? And can a sink be later than `t`?

</details>

## Theory

### Why a model needs somewhere to look

The weights of the softmax always add up to 1. A head that finds nothing useful cannot look at nothing: it has to put its weight somewhere. In training, the first words are visible from everywhere, so the model learns to put it there, and learns to make the values of these words so small that this adds little. When the first words are gone, the same weight falls on words with real content, and these are added although they do not matter.

## Explanation

For the mask, a cell is open for one of two reasons. The first is in the mask of the window already. The second is the condition for sinks, and it needs the part `j <= i`, or the first words would look into the future.

In the store, the window starts at `t - window_size + 1`, but not before the end of the sinks. With `max` the two pieces can never overlap, and at the start of a text no negative position comes out. The sinks in turn end at `t + 1` at the latest.

The words between sinks and window are gone for good. With this, a model writes on without end and stays fluent, but it does not remember more. In the paper there is a second trick: the positions are counted within the store and not within the text, so that the model never meets a position larger than in training. The authors also trained a model with an extra word at the start that is there only to be the sink, and then this one word is enough.

## Afterwards

<details>
<summary>Why does a model break when the first words leave the window?</summary>

It has learned to put attention that it does not need on them. Without them, the softmax puts that weight on words with content, and the sums change.

</details>

<details>
<summary>Do attention sinks give a model a longer memory?</summary>

No. What lies between the first words and the window is lost. They keep the text fluent and the store at a fixed size.

</details>
