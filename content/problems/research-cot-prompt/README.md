---
name: research-cot-prompt
title: Examples that think aloud
tags: [prompting, reasoning]
difficulty: Beginner
---

## Statement

A model that has learned to continue text answers a question in the style of what stands before it. If the examples in the prompt show a question and a bare answer, it gives a bare answer. If they show the steps in between, it writes down steps as well, and gets more questions right. This is *chain of thought* prompting. A model that was not trained to reason by itself needs such examples.

Room in the prompt is limited, and examples with their steps are long. So one takes as many as fit.

Write `build_prompt(examples, question, budget, count)`.

- `examples` is a list of `(question, steps, answer)`, the most useful one first. `count(text)` returns the number of tokens of a text, and the whole prompt may have at most `budget`.
- An example becomes two lines, and the new question comes last, with an open answer:

```text
Q: <question>
A: <steps> The answer is <answer>.

Q: <the new question>
A:
```

- Between two blocks is one empty line. Nothing comes after the last `A:`.
- Go through the examples from the most useful one on, and take each one with which the prompt still fits. One that is too long is skipped, and the next one may fit again.
- The most useful one stands *last*, right before the new question. A model pays most attention to what is close.

### Example

Three examples, counted in words. With 48 of them, the second one does not fit, and the third one does.

```python
examples = [
    ("2 cars, 3 more come. How many?", "2 + 3 = 5.", "5"),
    ("5 bags of 4 apples. How many?", "5 bags of 4 make 5 x 4 = 20.", "20"),
    ("9 birds, 2 fly off. How many?", "9 - 2 = 7.", "7"),
]
question = "3 boxes of 6 eggs. How many?"
words = lambda text: len(text.split())
print(build_prompt(examples, question, budget=48, count=words))
```

```text output
Q: 9 birds, 2 fly off. How many?
A: 9 - 2 = 7. The answer is 7.

Q: 2 cars, 3 more come. How many?
A: 2 + 3 = 5. The answer is 5.

Q: 3 boxes of 6 eggs. How many?
A:
```

### Rules

- If the prompt is too long even without any example, raise a `ValueError`.
- Count the tokens of the whole prompt, not of its pieces: a tokenizer may join what stands on both sides of a border.
- `examples` is not changed.

### Hints

<details>
<summary>Hint 1: from the list to the text</summary>

Write a small function that turns a list of chosen examples and the question into the whole prompt. Then the length of any choice is one call away.

</details>

<details>
<summary>Hint 2: the order</summary>

You choose from the most useful one on, but it has to stand at the end. At which side of the list of chosen examples does each new one go?

</details>

## Theory

### Why writing steps down helps

A model computes the same amount for each token that it writes. If the first token of the answer has to be the result, all the work has to fit into this one step. If it writes down steps, each step can build on what was written before, and the paper serves as its memory.

It also means that the steps have to come *before* the answer. If the examples give the answer first and an explanation after it, the answer comes without any thinking, and the explanation defends it.

### What the examples do

They show the form more than the content. In one study, examples with wrong steps helped nearly as much as right ones, as long as they were about the question and went through it in order. So it pays to choose examples that are close to the question, and to keep the form strict: with "The answer is" at the end of each, the answer can be [found by a program](research-cot-extract-answer).

## Explanation

The prompt ends with `A:` and not with `A: `. Most tokenizers put the space at the start of the next word. A space at the end of the prompt would be a token of its own, which rarely stands there in real text, and the model stumbles over it.

Models that were trained to reason do this without any examples. For them, one asks the question plainly, and long examples can even get in the way.

## Afterwards

<details>
<summary>Why does it help a model to write down the steps before the answer?</summary>

Each token gets the same amount of computing. With steps, the work is spread over many tokens, and each builds on what is written already.

</details>

<details>
<summary>Why do the steps in the examples stand before the answer and not after it?</summary>

The model copies the order. An answer that comes first is given without thinking, and the steps after it can no longer change it.

</details>
