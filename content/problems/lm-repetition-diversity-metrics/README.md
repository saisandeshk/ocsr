---
name: lm-repetition-diversity-metrics
title: One good story, told every time
tags: [language-models, evaluation, decoding]
difficulty: Beginner
---

## Statement

Ask a model a hundred times for a story. Each one may read well and hardly repeat itself. But if all hundred are about the same fox in the same snow, the model knows one story. No single text shows this. One has to look at all of them together.

The usual measure counts *n-grams*, pieces of $n$ tokens in a row. The *distinct share* is the number of different n-grams, divided by the number of all n-grams.

Write `variety(samples, n)`, which returns two numbers for a list of texts:

1. *within*: the distinct share of each text by itself, averaged over the texts.
2. *across*: the distinct share of the n-grams of all texts together.

### Example

Three models, each with three texts. The first runs in circles, the second always tells the same, and the third does neither.

```python
texts = ["a fox in the snow", "two men in a boat", "it rained all day long"]
fox, men, rain = [text.split() for text in texts]
models = {
    "circles": [["go"] * 5, ["sit"] * 5, ["run"] * 5],
    "one story": [fox, fox, fox],
    "many stories": [fox, men, rain],
}
for name, samples in models.items():
    within, across = variety(samples, 2)
    print(f"{name:12}  within {within:.2f}  across {across:.2f}")
```

```text output
circles       within 0.25  across 0.25
one story     within 1.00  across 0.33
many stories  within 1.00  across 1.00
```

### Rules

- A text is a list of tokens: words or whole numbers.
- An n-gram never reaches from one text into the next.
- A text with fewer than $n$ tokens has no n-gram and is left out of the average. If no text has any, both numbers are 0.0.

### Hints

<details>
<summary>Hint 1: how many pieces a text has</summary>

In a text of 5 tokens, a piece of 2 can start at 4 places. A list cannot be put into a `set`, but a `tuple` can.

</details>

<details>
<summary>Hint 2: one question, asked twice</summary>

Both numbers are the distinct share of a list of pieces. For the first one, there is a list for each text. For the second one, a single long list. A small function for the share serves both.

</details>

## Theory

### What the two numbers tell

| within | across | what is going on |
| --- | --- | --- |
| low | low | the texts run in circles: the temperature is too low, or a [penalty](lm-repetition-penalties) is missing |
| high | low | every text is fine, and all are alike |
| high | high | many different texts, good or bad |

The case in the middle is common after a model was trained on what people like best. It has found an answer that nobody dislikes, and gives it every time.

### Only compare what is equally long

The share falls with the amount of text, even for somebody who never repeats a thought: "of the" is bound to come again. If words come up as often as in real language, about 80 % of 100 words are different ones, but only 40 % of 10,000 and 20 % of 100,000. So take the same number of texts of the same length for each model, and count with the same tokenizer.

## Explanation

The pieces of the texts are collected before they are counted, and the texts are never joined. In one long list of tokens, "snow" at the end of a text and "a" at the start of the next would form a piece that nobody has written.

A high number is no praise. Tokens drawn at random have a distinct share close to 1. So these numbers stand beside a measure of quality, and never in its place.

`n = 1` says how rich the choice of words is. `n = 4` finds whole phrases that come back.

## Afterwards

<details>
<summary>Every text of a model has a high distinct share. Why may its texts still lack variety?</summary>

Each text repeats nothing from itself, but the texts can repeat each other. Only the n-grams of all texts together show that.

</details>

<details>
<summary>Why can the distinct share of a short text not be compared with that of a long one?</summary>

It falls with the length, since common words and phrases come up again. Only equal amounts of text are comparable.

</details>
