---
name: lm-masked-token-corruption
title: "BERT's blanks: 80, 10 and 10"
tags: [pretraining, bert]
difficulty: Intermediate
---

## Statement

BERT learns by filling in blanks. About 15% of the tokens of a text are chosen, and the model has to say what stood there. But a chosen token does not always become a blank. With only blanks, the model would learn to look at a token closely when it is `[MASK]`, and real texts have no `[MASK]` in them. So some of the chosen tokens become a random word, and some stay what they are.

Write `mask_tokens(ids, mask_id, vocab_size, special_ids, rng, mask_prob=0.15)`. `ids` is an array of token numbers of any shape. Every position is chosen with the probability `mask_prob`, independently of all others, unless its token is in `special_ids`. What happens to a chosen token is a matter of chance too:

| chance | the input gets | the label is |
|---|---|---|
| 80% | `mask_id` | the original token |
| 10% | a random token from 0 to `vocab_size - 1` | the original token |
| 10% | the original token | the original token |
| not chosen | the original token | -100 |

It returns `(inputs, labels)`, two arrays of the shape of `ids`. The loss skips every position with the label -100.

### Example

Two sentences between the special tokens 101 and 102. The mask is 103, and half of the tokens are chosen so that there is something to see. In the first row, 12 became the random word 781. In the second, 22 stayed although it was chosen: only its label tells. If you draw in another order, your blanks are elsewhere.

```python
ids = np.array([[101, 11, 12, 13, 14, 102], [101, 21, 22, 23, 24, 102]])
rng = np.random.default_rng(234)
inputs, labels = mask_tokens(ids, 103, 1000, {101, 102}, rng, mask_prob=0.5)
print(inputs)
print(labels)
```

```text output
[[101 103 781 103  14 102]
 [101 103  22  23  24 102]]
[[-100   11   12   13 -100 -100]
 [-100   21   22 -100 -100 -100]]
```

### Rules

- `rng` is a generator from `np.random.default_rng`. All chance comes from it, so the same seed gives the same result. The order in which you draw is up to you.
- Special tokens are never chosen, and their label is -100. A random token may be any token, a special one too.
- Each random token is drawn by itself.
- `ids` stays as it was. Both results hold whole numbers.

### Hints

<details>
<summary>Hint 1: a coin for every position</summary>

`rng.random(shape)` gives a number between 0 and 1 for every position. How do you turn it into "yes" with a probability of 0.15? Which positions have to be taken out again?

</details>

<details>
<summary>Hint 2: one draw for three cases</summary>

A second number for every position decides between the three cases. In which part of the range from 0 to 1 does each case lie, if its length is its probability?

</details>

<details>
<summary>Hint 3: write where a mask is true</summary>

`a[mask] = b[mask]` copies only the places where `mask` is `True`. Fill the labels with -100 first, and write into copies.

</details>

## Explanation

Two draws make the decisions independent: the first one chooses, the second one picks the case. Splitting one number into the ranges below 0.8, from 0.8 to 0.9 and above gives exactly the shares 80, 10 and 10. If you draw anew for the second case, "80% mask, and 10% of the others random", the random tokens are only 2%. That mistake is hard to see, because the training runs and only gets a little worse.

The labels know nothing of the three cases. Wherever a token was chosen, the original is the answer. That is the point of the last 10%: the model cannot tell which tokens it will be asked about, so it has to have a good idea of each one.

`rng.integers(0, vocab_size, ids.shape)` draws more random tokens than are used. That is cheap, and it avoids counting how many are needed.

Hugging Face's `DataCollatorForLanguageModeling` does the same, and its label for "do not ask" is -100 too, because PyTorch's `cross_entropy` ignores that number unless you tell it otherwise. The masks are drawn anew each time a text comes up, so the model gets other blanks in every epoch.

## Afterwards

<details>
<summary>What happens to the tokens that BERT chooses, and in which shares?</summary>

80% become `[MASK]`, 10% a random token, and 10% stay as they are. The original is the label in all three cases.

</details>

<details>
<summary>Why are some chosen tokens left unchanged?</summary>

The model then cannot know which of the ordinary-looking tokens it is asked about, so it needs a good representation of all of them. Real texts have no `[MASK]` at all.

</details>

<details>
<summary>What is the label -100 for?</summary>

It marks the positions that the loss skips. Only chosen positions are scored.

</details>
