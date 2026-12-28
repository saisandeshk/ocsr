---
name: production-synthetic-data-templated-pair-generation
title: Questions out of a table
tags: [data, synthetic-data, strings]
difficulty: Intermediate
---

## Statement

A company has a table with all of its products, and wants a model that answers questions about them. Nobody has written such questions. But they can be made: "What does the {name} weigh?" with the answer "{weight} kg", for each row of the table and each way of asking. An afternoon gives a hundred thousand pairs of question and answer, and every answer is right, because it comes from the table.

Two mistakes wait here. A question can have *several* answers. If two lamps are called "Luna", then "What does the Luna weigh?" has no right one, and the model would learn to guess. And if questions about the same product stand in the training and in the test, the test measures memory.

A row is a dict. A *template* is a pair of texts, the question and the answer, with the names of columns in braces.

- `make_pairs(rows, templates)` returns a list of dicts with `"question"`, `"answer"` and `"row"`, the number of the row, counted from 0. Go through the templates in their order, and for each through the rows. Leave out a row for which a column that the template needs is missing or `None`. If a question comes up with different answers, leave out *all* pairs with this question. If it comes up again with the same answer, keep the first one only.
- `split(pairs, share, seed)` returns two lists, one for the training and one for the test. All pairs of a row go to the same side. A row goes to the test if `chance(row, seed)` is below `share`. That function is in the starter and gives each row a fixed number between 0 and 1.

### Example

```python
lamps = [
    {"name": "Luna", "weight": 2, "color": "red"},
    {"name": "Sol", "weight": 5, "color": None},
    {"name": "Luna", "weight": 3, "color": "red"},
]
templates = [("What does the {name} weigh?", "{weight} kg"),
             ("Which color is the {name}?", "It is {color}.")]
for pair in make_pairs(lamps, templates):
    print(pair)
```

```text output
{'question': 'What does the Sol weigh?', 'answer': '5 kg', 'row': 1}
{'question': 'Which color is the Luna?', 'answer': 'It is red.', 'row': 0}
```

### Rules

- A template uses only the names of columns in braces, like `{weight}`, in the question, in the answer, or in both.
- The order of the pairs is that in which they were made. In `split`, both lists keep it.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: which columns does a template need?</summary>

`string.Formatter().parse(text)` goes through a template and gives the name in each pair of braces. A regular expression for `{...}` does as well.

</details>

<details>
<summary>Hint 2: first collect, then sort out</summary>

While you make the pairs, you cannot know yet whether a question will come up again with another answer. So collect all answers for each question first. After that, it is known which questions are clean.

</details>

## Theory

### Why several ways of asking

With one template for each fact, the model learns the sentence and not the fact. It answers "What does the Sol weigh?" and fails at "How heavy is the Sol?". Ten ways of asking for the same thing teach it what is meant. They can be written by hand, or by a large model that is asked for other wordings.

### Why the split goes by rows

A pair in the test is meant to stand for a question that the model has never seen. If "What does the Sol weigh?" is in the training, "How heavy is the Sol?" is no new question. So everything that is about the same row has to stay together. The same holds for patients, for users, and for all data that come in groups.

The number for each row is computed from its number and a seed, and does not depend on the other rows. If the table grows tomorrow, every old row stays on its side.

## Explanation

Questions with several answers are the reason why one cannot trust such data without a look. In a table with thousands of rows, there are always two with the same name. Keeping one of the two answers would be the worst choice: it looks clean, and it is wrong in half of the cases.

Such questions are not useless. With another template, "What does the red Luna weigh?", some of them have one answer again.

Data out of templates are right but dull. A model that sees nothing else learns to write like a form. So one mixes them with real conversations, and lets [checks](production-synthetic-data-quality-filter) decide what is good enough.

## Afterwards

<details>
<summary>What has to happen to a question in generated data that has two different answers?</summary>

It has to go, with both answers. Whichever one is kept, the model would learn to guess.

</details>

<details>
<summary>How does one split generated questions into training and test?</summary>

By what they are about. All questions about the same row go to the same side, or the test asks for something that the training has told.

</details>
