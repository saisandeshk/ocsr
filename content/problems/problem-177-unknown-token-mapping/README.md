---
name: problem-177-unknown-token-mapping
title: A few words cover most of a text
tags: [language-models, tokenization]
difficulty: Beginner
---

## Statement

A word tokenizer has a list of words with [a number for each](seq-tokenization-vocabulary-building). Every other word becomes the same `<unk>`, and what it said is lost. How long does the list have to be? The beginning is cheap: in the Brown corpus, a million words of American English, 135 different words make up half of the text. The end is not.

- `vocabulary_for(words, coverage)` returns the shortest list of words that covers at least the share `coverage` of the text `words`. A word that appears five times covers five places. The most frequent word comes first.
- `unknown_share(words, vocabulary)` returns the share of the places in `words` whose word is not in `vocabulary`, as a float.

`words` is a list of strings, a text that has been cut already.

### Example

Two words cover 40% of this text. For twice as much, one needs four times as many. In a new text, two of five places are lost.

```python
text = "the cat sat on the mat the cat ran to the door a dog barked".split()
print(vocabulary_for(text, 0.4))
print(vocabulary_for(text, 0.8))
new = "the cat chased the parrot".split()
print(unknown_share(new, vocabulary_for(text, 0.8)))
```

```text output
['the', 'cat']
['the', 'cat', 'a', 'barked', 'dog', 'door', 'mat', 'on']
0.4
```

### Rules

- Words that are equally frequent come in alphabetical order.
- The list is long enough as soon as `covered / len(words) >= coverage`, where `covered` is the number of places covered so far. `coverage` lies between 0 and 1. For 0, the list is empty.
- An empty text gives an empty list, and its unknown share is `0.0`.
- `The` and `the` are two words.

### Hints

<details>
<summary>Hint 1: which word next?</summary>

You may add one word to the list. Which one covers the most places that are still open? Does this choice ever turn out wrong later?

</details>

<details>
<summary>Hint 2: two orders in one</summary>

Large counts first, but letters from a to z. A key for `sorted` can be a pair.

</details>

<details>
<summary>Hint 3: when to stop</summary>

Look whether the share is reached before you add a word, not after. Then a coverage of 0 needs no case of its own.

</details>

## Theory

### Every tenfold list adds the same number of points

Count the words of any long text and sort them by frequency. The word at rank $r$ appears about $1/r$ times as often as the first one. This is Zipf's law, an observation and not a theorem. With $N$ different words, the first $K$ of them then cover

$$\frac{1 + \frac12 + \dots + \frac1K}{1 + \frac12 + \dots + \frac1N} \approx \frac{\ln K + 0.58}{\ln N + 0.58}$$

of the text. For a million different words, the bottom is about 14.4. The first thousand words cover 52%, the first ten thousand 68%, the first hundred thousand 84%. Each time the list gets ten times as long, one gains the same 16 points, because $\ln 10 / 14.4 = 0.16$.

So a word list is never finished. Each word also needs a row in the table of the model, and the rows of the rare words see hardly any training.

## Explanation

Taking the most frequent word each time gives the shortest list. Every word costs the same, one entry, so any other list of the same length covers at most as many places.

The share is compared as `covered / len(words)`. Written as `covered >= coverage * len(words)` it looks the same, but `0.55 * 100` is `55.00000000000001` in floating point, and a list that covers exactly 55 of 100 places would be found too short.

`unknown_share` counts places, not different words. The first number is what the model feels. The second one is always much worse: about half of the different words in a corpus appear a single time.

`<unk>` hits the words that carry the meaning: names, numbers, new words, typing errors. Tokenizers of today avoid it altogether. They keep the frequent words whole and write the rare ones [in pieces](seq-tokenization-bpe-single-merge), down to single bytes, so that nothing is unknown and the list stays at some ten or hundred thousand entries.

## Afterwards

<details>
<summary>Why is a word list for a language never long enough?</summary>

The frequent words are covered quickly, but after that each tenfold list adds only about the same few points. New words, names and typing errors keep coming.

</details>

<details>
<summary>135 words cover half of a text of a million words. Why does the other half need tens of thousands?</summary>

The frequency falls about as one over the rank. The words further down are many, and each of them covers very few places.

</details>

<details>
<summary>What do tokenizers do today instead of writing `<unk>`?</summary>

They write rare words in smaller pieces, down to single bytes. Every text consists of bytes, so nothing is unknown.

</details>
