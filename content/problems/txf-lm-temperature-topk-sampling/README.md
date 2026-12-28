---
name: txf-lm-temperature-topk-sampling
title: "Draw the next word, but only among the best k"
tags: [llm, decoding, sampling]
difficulty: Intermediate
---

## Statement

A model that always takes its best word writes stiff and repetitive texts. So one draws the next word by its probability. But a vocabulary has 100,000 words, and most of them are nonsense at any given place. Each has a tiny probability, and together they have a good part of it. Every few words, one of them would come up. Top-k sampling leaves only the $k$ best words in the draw.

- `scale_and_filter_logits(logits, temperature, top_k)` divides the scores by the [temperature](problem-192-temperature-sampling) and sets all but the `top_k` best of each row to `-inf`. With `top_k=None`, all words stay. `logits` is `(..., V)`, and so is the result.
- `sample_next_tokens(logits, temperature, top_k, rng)` draws one word for each text. `logits` is `(B, V)`, the result `(B,)`, whole numbers.

For the draw, `rng.random(B)` gives one number $u$ between 0 and 1 for each text. Lay the probabilities side by side, and look where $u$ falls:

```text
word        0        1          2      3
        ├───────┼────────────┼─────┼───────┤
        0      0.2      ▲   0.6   0.75     1
                        u = 0.41, so it is word 1
```

The drawn word is the first one at which the running sum of the probabilities is greater than $u$. `softmax_last_axis(Z)` is there for you.

### Example

With `top_k=2`, only the words 1 and 3 are left. Among 10,000 draws, their shares are close to their probabilities 0.731 and 0.269.

```python
logits = np.array([[0.0, 3.0, 1.0, 2.0]])
print(scale_and_filter_logits(logits, temperature=1.0, top_k=2))
rng = np.random.default_rng(0)
many = np.repeat(logits, 10000, axis=0)
drawn = sample_next_tokens(many, 1.0, 2, rng)
print(np.bincount(drawn, minlength=4) / 10000)
```

```text output
[[-inf   3. -inf   2.]]
[0.     0.7325 0.     0.2675]
```

### Rules

- `rng.random(B)` is called once, and nothing else of `rng`. The same seed then gives the same words.
- If several words share the score at the border, all of them stay, so there can be more than `top_k`. A `top_k` larger than the vocabulary keeps everything.
- A word that was filtered out is never drawn, whatever $u$ is. $u$ can be exactly 0, and it is always below 1.
- The temperature is above 0. No loops, and the logits that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: where the border is</summary>

A word stays if its score is at least as high as the k-th best score of its row. Do you need the whole row in order for that?

</details>

<details>
<summary>Hint 2: comparing gives you the place</summary>

Compare the running sums with $u$. In each row you get `False, False, True, True`. How do you find the first `True` in all rows at once? What does this function say if there is none?

</details>

<details>
<summary>Hint 3: a sum that is not quite 1</summary>

The last running sum can be 0.9999999999999998. What happens if $u$ lies above it? What would you have to do with $u$, so that this cannot happen?

</details>

## Explanation

The k-th best score is found by `np.partition`, which puts the number at place `-k` where it would stand in a sorted row, and does not sort the rest. Every row has its own border, so it needs an axis to be compared with the row.

Two borders of the draw are worth a look. If the comparison were `>=`, then $u = 0$ would pick word 0 even if its probability is 0. And because of rounding, the last running sum can lie a hair below 1. If $u$ falls into the gap, the comparison finds nothing, and `argmax` answers 0 for a row without any `True`. The solution multiplies $u$ by the last sum, so $u$ always lies inside. Such a mistake shows up once in billions of draws, and then as a word that makes no sense.

A fixed $k$ is a compromise. After "The capital of France is", a single word is right, and $k = 50$ lets 49 wrong ones in. After "My favorite food is", hundreds are fine. [Top-p sampling](lm-top-p-nucleus-sampling) and [min-p](lm-min-p-sampling) adapt the number of words to the case.

The temperature does not change which words are kept, only their shares afterwards. In libraries, the temperature is applied first, and then the filters.

`np.random.choice` with `p=...` draws the same way inside, but only for one row at a time. PyTorch has `torch.multinomial` for whole batches.

## Afterwards

<details>
<summary>What does top-k sampling prevent?</summary>

That a nonsense word is drawn. Each has a tiny probability, but there are so many that one of them would come up again and again.

</details>

<details>
<summary>How do you draw from given probabilities with one number between 0 and 1?</summary>

Take the running sum of the probabilities. The first place where it is greater than the number is the drawn one.

</details>
