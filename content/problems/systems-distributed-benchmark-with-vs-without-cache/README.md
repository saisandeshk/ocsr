---
name: systems-distributed-benchmark-with-vs-without-cache
title: How often is each word read? What a cache saves, and when it saves nothing
tags: [inference, performance]
difficulty: Intermediate
---

## Statement

A language model writes one word at a time. For each of them it needs the whole text so far, and in its plainest form it sends the whole text through the network again and again. A [KV cache](inf-kv-autoregressive-cache) keeps what was worked out for the earlier words, and then only the newest word has to go through. How much is that worth?

Count the words that go through the network, for `new` words that are written after a prompt of `prompt` words.

- *Without* the cache, every step sends in the whole text: the prompt for the first new word, one word more for the second, and so on.
- *With* the cache, the first step sends in the prompt, and every other step only the word that was written last.

Some models can look at only so many words, their *window*. If the text gets longer, only the last `window` words are sent in. For a model with a [learned vector for each place](seq-embeddings-learned-positional-embedding), this spoils the cache: the text moves by one place, every word stands at another place than before, and what was kept is wrong. So in each step in which the text is longer than the window, all `window` words go through again, cache or not.

Write

- `words_read(prompt, new, cache, window=None)`: the number of words that go through the network in all steps together. `cache` is `True` or `False`.
- `times_less(prompt, new, window=None)`: the number without the cache, divided by the number with it.

### Example

Two words and eight new ones, which one can count by hand. Then a long answer. In the last line the window is 128, and the text has reached it after a tenth of the answer.

```python
print(words_read(2, 8, cache=False), words_read(2, 8, cache=True))
print(round(times_less(10, 1000), 1))
print(round(times_less(10, 118, window=128), 1))
print(round(times_less(10, 1000, window=128), 1))
```

```text output
44 9
505.0
63.6
1.1
```

### Rules

- The last word that is written does not go through the network any more.
- A text that is exactly as long as the window still fits.
- `prompt` and `new` are at least 1. A prompt can be longer than the window. Then only its last words are sent in, in the first step as well.

### Hints

<details>
<summary>Hint 1: how long is the text?</summary>

Go through the steps one by one. How many words are there in step 0, and how many in step $i$?

</details>

<details>
<summary>Hint 2: when is one word enough?</summary>

Three things have to be true: there is a cache, something has been kept already, and the text still fits into the window.

</details>

## Theory

### A square against a line

Without the cache, $n$ new words after a prompt of $p$ cost

$$\sum_{i=0}^{n-1} (p + i) = np + \frac{n(n-1)}{2}$$

words, which grows with the square of $n$. With it, they cost $p + n - 1$. So the longer the answer, the more the cache saves: for a long answer about half as many times as there are words in it.

### Fewer words, but not as many times faster

The count is about arithmetic. A step that sends in one word reads all the weights from the memory as well, and does very little with them, so the [memory is what it waits for](inf-prefill-decode-bottleneck). A long text at once uses the chip much better. The cache still wins by far, but not by a factor of 500.

## Explanation

The loop says exactly what happens, and the formula would only make it shorter. With the window, the loop is the safer way: three cases in one line.

Models of today have no learned vector for each place. They turn queries and keys by an angle that depends on the place ([RoPE](inf-kv-rope-decoding)), and what counts is only the distance between two words. If the oldest words fall out of the window, the kept ones stay right, and the cache goes on working. That is one of the reasons why this way has won.

The small GPT that you may have built with learned places has the problem in full: as soon as its text is longer than the window, a cache is of no use to it.

## Afterwards

<details>
<summary>How much work does a KV cache save for an answer of 1,000 words?</summary>

Without it, the whole text goes through the network for every word, about half a million words in all. With it, about a thousand.

</details>

<details>
<summary>Why is a cache useless in a model with learned places, once the text is longer than the window?</summary>

The text moves by one place with every word. Each word then stands at another place, its vector is another one, and what was kept no longer fits.

</details>
