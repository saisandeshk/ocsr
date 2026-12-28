---
name: production-synthetic-data-adversarial-variants
title: A typing mistake, and the answer is another one (robustness)
tags: [evaluation, data]
difficulty: Intermediate
---

## Statement

A model sorts letters from customers and gets 94 of 100 right. The test letters were typed carefully. Real ones are in capitals, have typing mistakes and begin with "hello, sorry to bother you". Does the model still get them right?

One can find out without new letters: change the ones there are, in ways that leave their meaning alone, and look whether the answer stays. `changes` is a dictionary from a name to a function that turns a text into another one.

Write `robustness(model, examples, changes)`. `examples` is a list of pairs `(text, answer)`, and `model(text)` returns an answer. The result is a triple:

1. the share of the examples that are right as they are,
2. the share of the examples that are right as they are *and* with each of the changes,
3. a dictionary from the name of each change to the share of examples that it breaks, among those that were right and that it changes at all. If there is none, the value is `None`.

### Example

```python
def model(text):
    good = sum(text.count(w) for w in ("great", "love", "thanks"))
    bad = sum(text.count(w) for w in ("broken", "late", "refund"))
    return "complaint" if bad > good else "praise"

examples = [("The lamp came broken, I want a refund", "complaint"),
            ("I love it, thanks", "praise"),
            ("It is late again", "complaint"),
            ("My lamp has a crack", "complaint"),
            ("Such a great shop", "praise")]
changes = {"capitals": str.upper,
           "polite": lambda t: "Hello and thanks for your time. " + t,
           "typing": lambda t: t.replace("ro", "or"),
           "commas": lambda t: t.replace(",", "")}
plain, robust, broken = robustness(model, examples, changes)
print(plain, robust)
print(broken)
```

```text output
0.8 0.4
{'capitals': 0.5, 'polite': 0.25, 'typing': 0.0, 'commas': 0.0}
```

### Rules

- A change that leaves a text as it is does not count for this text.
- The model is asked at most once about each text, since every call costs. The same text can come up several times, among the examples or after two different changes.
- There is at least one example.

### Hints

<details>
<summary>Hint 1: remember the answers</summary>

A dictionary from text to answer is enough. Ask the model only if the text is not in it yet. `functools.cache` does the same for a function.

</details>

<details>
<summary>Hint 2: the numbers of a change</summary>

For each change, count two things: the examples that were right and whose text it changes, and how many of these are wrong now.

</details>

## Theory

### Two kinds of right

The first share says how often the model is right with texts like those of the test. The second one says how often one can rely on it when somebody writes the same thing in another way. The distance between the two is often large, and it shows what the model has really learned: here a few words in small letters, and nothing about lamps.

For the second share, an example counts only if everything is right. So it falls with each change that is added, and can only be compared for the same set of changes.

### Is the change harmless?

The method assumes that the right answer stays the same. For capitals that is so. But "It is not late" without its short words becomes "late", and that is something else. Swapping a name can change the answer if it matters who writes. Before one trusts the numbers, a person should read twenty changed texts and answer them.

## Explanation

The model of the example is right in four of five cases, and with every change in two. In capitals it finds none of its words, and then every letter is praise. And whoever says thanks before complaining is no longer heard.

What breaks often can go into the training, as further examples with the same answer. That helps, but the test then needs changes that were not used in training. Otherwise one measures whether the model has learned the changes by heart.

Changes that were made to hit a certain model are called *adversarial*. Somebody searches for the smallest change that turns the answer. With pictures, a pattern that no eye can see is enough. With texts, one looks for words that can be swapped. A model that survives a list of harmless changes is not yet safe from somebody who searches.

## Afterwards

<details>
<summary>A model has 94 percent on its test. Why may it be much worse in real use, and how can one find out without new data?</summary>

Real texts are written differently. One changes the test texts in ways that keep their meaning, and counts how often the answer changes with them.

</details>

<details>
<summary>What must be checked before one trusts such a test?</summary>

That the changes really keep the right answer. A person should read a sample of the changed texts.

</details>
