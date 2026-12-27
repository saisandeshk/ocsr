---
name: research-gpt3-few-shot-prompt
title: "Few-shot prompts: a pattern to go on with"
tags: [transformers, llm, prompting]
difficulty: Beginner
---

## Statement

GPT-3 showed that a large model can pick up a task from its prompt alone. A few solved examples come first, then a new input with its answer left open. The model does what it always does: it goes on with the text. If the text is a pattern, the next piece of the pattern is the answer.

It does not know that you wanted one answer only. After it, the model often writes the next example of the pattern, and one more. The separator that you put between the examples tells you where to cut.

**The prompt.** `build_few_shot_prompt(examples, query, sep="\n\n")` takes a list of pairs `(input, output)` and a new input. Every example becomes `input => output`, the new input becomes `query =>`, and `sep` stands between them.

**The answer.** `read_answer(completion, sep="\n\n")` takes the text that the model wrote after the prompt. It returns what stands before the first `sep`, without white space around it.

### Example

Two examples of a translation, then the word that you want to know. The second part is what a model could write after this prompt: the answer, and a further example that nobody asked for.

```python
examples = [("dog", "chien"), ("house", "maison")]
prompt = build_few_shot_prompt(examples, "cat")
print(prompt)
print("-----")
print(read_answer(" chat\n\nbird => oiseau\n\nfish => poisson"))
```

```text output
dog => chien

house => maison

cat =>
-----
chat
```

### Rules

- The examples keep their order, and the list stays as it was.
- Without examples, the prompt is the query and its arrow.
- The prompt ends with `=>`. No space and no separator follows.
- A completion without a separator is the answer as a whole.

### Hints

<details>
<summary>Hint 1: what stands between the pieces</summary>

Three pieces have two separators. If you add one after every piece, the prompt ends with a separator too many. Which method of a string puts something only between the pieces?

</details>

<details>
<summary>Hint 2: the query is a piece too</summary>

Make a list of all pieces first, the examples and then the query. After that, nothing about the query is special.

</details>

<details>
<summary>Hint 3: cut at the first separator</summary>

`"a|b|c".split("|")` gives all parts, and `"a|b|c".partition("|")` gives what stands before the first `|`, the `|` itself, and the rest. What does each of them give for a text without a `|`?

</details>

## Theory

### Why the last character matters

A language model reads tokens, not characters. In the vocabulary of GPT-3, a space belongs to the word after it: the text ` chat` starts with a token that has the space inside. If your prompt ends with `=> `, the space is already spent, and the model has to go on with a word that has none in front. After an arrow and a space, it has rarely seen that. One invisible character more can make the answers worse.

## Explanation

`join` puts the separator between the pieces and nowhere else. The query is the last piece in the list, so the prompt ends with its arrow, and without examples there is one piece and no separator.

`partition` cuts at the first separator. If there is none, it returns the whole text as its first part, so the last rule needs no `if`. `strip` takes away the space that the model writes before its answer.

Real programs do not wait for the model to finish. They hand it the separator as a stop sequence, and the generation ends as soon as the separator is written. The cut is the same, and nobody pays for examples that are thrown away.

The weights of the model do not change in all this. The examples have an effect only through the text that comes before the answer, and they are gone with the next prompt.

## Afterwards

<details>
<summary>What do the examples in a few-shot prompt change about the model?</summary>

Nothing. The weights stay as they are. The examples are part of the text that the model goes on with.

</details>

<details>
<summary>Why should a prompt not end with a space?</summary>

In most vocabularies the space belongs to the start of the next word's token. A prompt that ends with one forces the model to continue with tokens that it rarely saw in this place.

</details>

<details>
<summary>What is a stop sequence for?</summary>

A model goes on with the pattern after its answer. The stop sequence, here the separator, ends the generation at the point where the next example would begin.

</details>
