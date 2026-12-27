---
name: lm-grammar-constrained-decoding
title: Output that always fits
tags: [language-models, decoding, structured-output]
difficulty: Intermediate
---

## Statement

A program that reads what a model wrote needs a number, or valid JSON, every time. Asking for it in the prompt works most of the time. *Constrained decoding* works always: before each token is drawn, the scores of all tokens that would break the form are set to $-\infty$, so their probability is 0.

What is allowed is written down as a small machine with states. It reads one character at a time, and a table says which state comes next. This one reads numbers such as `3` and `3.14`:

```text
           digit            .             digit
  start ----------> whole -----> point ----------> part
                    |   ^                          |   ^
                    +---+ digit                    +---+ digit
```

The table is a dict, `transitions[state, char]`. A character without an entry is not allowed in that state. The trouble is that a model writes tokens, and a token can have several characters, or cross from one state into another.

Write three functions:

- `advance(transitions, state, token)` reads all characters of the token and returns the state in which the machine ends, or `None` if one of them is not allowed.
- `allowed_token_ids(transitions, state, vocab)` returns the list of all indexes in `vocab` whose token can come next, from small to large.
- `mask_logits(logits, allowed)` returns the scores with $-\infty$ in every place whose index is not in `allowed`.

### Example

At the beginning `.1` cannot come, but after `3` it can. `1.2.3` can never come: its first four characters are fine, the fifth is not.

```python
transitions = {("whole", "."): "point"}
for d in "0123456789":
    transitions |= {("start", d): "whole", ("whole", d): "whole"}
    transitions |= {("point", d): "part", ("part", d): "part"}
vocab = ["3", ".1", "4.", "1.2.3", "pi"]
print(allowed_token_ids(transitions, "start", vocab))
state = advance(transitions, "start", "3")
print(state, allowed_token_ids(transitions, state, vocab))
print(mask_logits(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), [0, 2]))
```

```text output
[0, 2]
whole [0, 1, 2]
[  1. -inf   3. -inf -inf]
```

### Rules

- An empty token leaves the state as it is, but it is never allowed: a model could write it forever.
- A state can be any value that can be a key of a dict, 0 and the empty string included. `None` is never a state.
- The scores may be whole numbers. `logits` is not changed.

### Hints

<details>
<summary>Hint 1: one character after the other</summary>

`transitions.get((state, char))` gives the next state, or `None`. What do you do with a token whose first character fits and whose second does not?

</details>

<details>
<summary>Hint 2: a state with the number 0</summary>

`if not state` is true for `None`, and also for 0 and for `""`. Which comparison tells them apart?

</details>

<details>
<summary>Hint 3: from the other side</summary>

It is less work to begin with an array full of $-\infty$ and to write in the scores that are allowed. This also settles which type the result has, because an array of whole numbers cannot hold $-\infty$.

</details>

## Theory

### What the mask does to the probabilities

$e^{-\infty}$ is 0, so a masked token drops out of the sum of the softmax. The others keep their odds against each other. What is left is the distribution of the model under the condition that the next token fits. The model still decides, within what is allowed.

### It has to be able to end

The machine makes sure that nothing wrong is written. It does not make sure that the text gets finished: from every state there must be a way to one in which it may stop, and only there the token for the end is allowed. In the picture, `whole` and `part` are such states. In `point` the model cannot stop, because `3.` is no number.

## Explanation

`advance` is the table, applied once for each character. The loop ends at the first character that has no entry, and `is None` asks for exactly this case. `if not state` works for all machines whose states have names, and fails on the first one that numbers them from 0.

Reading only the first character of each token is the mistake that is seen last, because most tokens of a small test have one character. `1.2.3` begins well.

Going through the whole vocabulary at each step is slow with 100,000 tokens. The set of allowed tokens depends only on the state, so libraries such as Outlines compute it once for each state and look it up from then on. JSON needs more than a fixed number of states, since brackets can be nested to any depth. There the machine also gets a stack.

## Afterwards

<details>
<summary>How does constrained decoding make sure that the output has the right form?</summary>

Before each token is drawn, all tokens that would break the form get the score $-\infty$, which is the probability 0. So they cannot be drawn.

</details>

<details>
<summary>Why is it not enough to look at the first character of a token?</summary>

A token can have several characters and break the form at a later one. The machine has to read all of them.

</details>

<details>
<summary>What does the mask not take care of?</summary>

That the text comes to an end, and that what it says is true. For the end, every state needs a way to one in which the text may stop.

</details>
