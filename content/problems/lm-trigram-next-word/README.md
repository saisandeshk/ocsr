---
name: lm-trigram-next-word
title: Two words back
tags: [language-models, counting]
difficulty: Intermediate
---

## Statement

"the cat ..." What comes next? With one word back, `cat`, a model knows a little. With two it knows more. This one predicts the next word from the last two, and does it by counting: how often did each word follow this pair in the texts that it has read?

$$p(w \mid w_1 w_2) = \frac{\text{count}(w_1 w_2 w) + \alpha}{\sum_{w'} \big( \text{count}(w_1 w_2 w') + \alpha \big)}$$

Write `trigram_next_distribution(sentences, w1, w2, alpha=1.0)`. A sentence is a list of words. It returns the tuple `(vocab, probs)`:

- `vocab` is a sorted list of all words in the sentences and the end mark `</s>`.
- `probs` is an array with one probability for each word of `vocab`, in the same order.

The first word of a sentence has nothing before it. So every sentence is read with two start marks `<s>` in front and one end mark behind. The start marks can be asked for as `w1` and `w2`. They are never predicted, and are not in `vocab`.

### Example

After "the cat" came `sat` twice and `ran` once. A small $\alpha$ leaves a little for the others.

```python
sentences = [["the", "cat", "sat"], ["the", "cat", "ran"], ["the", "cat", "sat"]]
vocab, probs = trigram_next_distribution(sentences, "the", "cat", alpha=0.1)
print(vocab)
print(probs.round(3))
```

```text output
['</s>', 'cat', 'ran', 'sat', 'the']
[0.029 0.029 0.314 0.6   0.029]
```

### Rules

- The probabilities add up to 1.
- A pair that was never seen gives every word the same probability.
- Sentences do not run into each other. What is passed in is not changed.

### Hints

<details>
<summary>Hint 1: three in a row</summary>

Take a sentence with its marks. `zip` of the sequence with itself, moved by one and by two, gives all groups of three.

</details>

<details>
<summary>Hint 2: which of them matter?</summary>

You are asked about a single pair. How many counts do you have to keep?

</details>

<details>
<summary>Hint 3: the order of the result</summary>

`probs` follows `vocab`. If you ask for the count of each word of `vocab` in that order, a word that never followed the pair has to give 0.

</details>

## Theory

### Why not ten words back?

With 10,000 words there are 100 million pairs, and most of them never appear, even in a large library. For groups of three it is a million times a million. The further a table looks back, the better its predictions are where it has seen something, and the rarer that is.

So for more than two or three words, counting comes to its end. "the cat sat" says nothing to such a table about "a dog sat", because to it all words are equally different. Networks get past this by giving each word a vector. What is learned about one context then also holds for those that are like it.

## Explanation

A `Counter` that keeps only what followed the pair in question is enough. If the function were asked many times, one would count once and keep a `Counter` for every pair.

Two start marks are needed because the first word is predicted from two things as well. With one, a sentence of one word would have no group of three, and the model would never learn how sentences begin.

`counts.sum() + alpha * len(vocab)` is what one divides by. For a pair without any count it is $\alpha V$, and every word gets $1/V$.

## Afterwards

<details>
<summary>Why do tables of counts not look back ten words?</summary>

There are so many possible contexts that nearly none was ever seen. Where nothing was seen, a table cannot say anything.

</details>

<details>
<summary>What can a network do with a context that it has never seen, and a table cannot?</summary>

Treat it like similar ones. Words have vectors in it, and similar vectors lead to similar predictions. For a table, two different contexts have nothing in common.

</details>
