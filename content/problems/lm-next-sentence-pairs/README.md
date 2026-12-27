---
name: lm-next-sentence-pairs
title: "Does this sentence follow? Pairs with a true label"
tags: [pretraining, bert, data]
difficulty: Beginner
---

## Statement

A text without any labels can still teach a model something, if you make a question out of it whose answer you know. BERT was trained on such a question beside its blanks: does the second sentence follow the first, or does it come from somewhere else? Half of the pairs should be real and half made up, and every label has to be true.

Write `make_pairs(docs, rng)`. `docs` is a list of documents, and each document is a list of sentences. For every sentence `a` with a sentence `b` right after it in the same document, throw a fair coin:

- **Real**: the pair is `(a, b, 1)`.
- **Made up**: the pair is `(a, s, 0)`, where `s` is a random sentence from a **different** document. Every sentence of the other documents is equally likely.

It returns the list of all pairs.

### Example

Two documents. The last sentence of a document has nothing after it, so there are three pairs. The one in the middle is made up here. If you draw in another order, it may be another one.

```python
docs = [["It rained.", "We stayed in.", "Then it stopped."],
        ["Cats sleep a lot.", "Mine sleeps on the desk."]]
for pair in make_pairs(docs, np.random.default_rng(18)):
    print(pair)
```

```text output
('It rained.', 'We stayed in.', 1)
('We stayed in.', 'Mine sleeps on the desk.', 0)
('Cats sleep a lot.', 'Mine sleeps on the desk.', 1)
```

### Rules

- `rng` is a generator from `np.random.default_rng`. All chance comes from it, so the same seed gives the same pairs.
- The pairs keep the order of the documents and of the sentences in them.
- A document of one sentence starts no pair, but its sentence can be drawn for others.
- With fewer than two documents there is nothing to draw from: raise a `ValueError`.
- `docs` stays as it was.

### Hints

<details>
<summary>Hint 1: which sentences start a pair</summary>

`zip(doc, doc[1:])` puts every sentence beside the next one. What does it give for a document with a single sentence?

</details>

<details>
<summary>Hint 2: where the others come from</summary>

Collect the sentences of all documents except this one in a list. You can tell the documents apart by their position in `docs`, even if two of them have the same text.

</details>

<details>
<summary>Hint 3: every sentence equally likely</summary>

If you draw a document first and then a sentence from it, the sentences of short documents come up more often. What do you draw from instead?

</details>

## Explanation

The made-up sentence has to come from another document. A random sentence from the same one could be the real next sentence, or one that would fit as well, and then the label 0 would be false. A model cannot learn from labels that are sometimes wrong in a way it cannot see.

One list with all sentences of the others makes each of them equally likely. It is built once for each document, not once for each pair.

The question turned out to be too cheap. Sentences from different documents are mostly about different things, so the model can compare the topics and never learns what it means to follow. RoBERTa left the question out and got better results. ALBERT asks another one instead: two neighboring sentences, are they in the right order? There the topic gives nothing away.

The pattern outlived the question. A real pair, a made-up pair and a label for free are also what trains models that match a query with a document, or an image with its caption. The care stays the same: a made-up pair must not be right by accident.

## Afterwards

<details>
<summary>Why do the made-up pairs take their second sentence from another document?</summary>

A sentence of the same document could be a true continuation. The pair would then carry a false label.

</details>

<details>
<summary>Why did later models drop next-sentence prediction?</summary>

It can be answered by comparing topics, because the made-up sentence comes from a different text. The model learns little about how sentences follow each other.

</details>
