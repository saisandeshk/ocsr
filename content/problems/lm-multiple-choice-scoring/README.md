---
name: lm-multiple-choice-scoring
title: Three ways to ask, three different results
tags: [evaluation, language-models]
difficulty: Intermediate
---

## Statement

"Which animal sleeps in a cave through the winter?" A test gives three answers to choose from. A language model does not click on one. It says how likely each of the three texts is after the question, token by token, and a program decides from these numbers which one it "prefers". There are three common ways to decide, and they often disagree:

- `"sum"`: add up the log-probabilities of all tokens of an answer. That is the probability of the whole text, and long answers have a hard time.
- `"mean"`: divide this sum by the number of tokens. Now long answers win whose end can be guessed from their beginning.
- `"gain"`: take the sum, minus the sum for the same answer *without* the question before it. So it counts how much the question has helped, and not how common the words are.

Write two functions.

- `choice_scores(given, alone, how)` returns one score for each of the $K$ answers, $(K,)$. `given` is a list of $K$ arrays, with the log-probability of each token of the answer after the question. `alone` holds the same without the question.
- `accuracy(questions, how)` returns the share of questions in which the right answer has the highest score. Each question is a tuple `(given, alone, label)`, and `label` is the position of the right answer.

### Example

Each way picks another animal. The right one is the brown bear.

```python
animals = ["a dog", "a brown bear", "a polar bear from the far north"]
given = [
    [-0.8, -1.2],
    [-0.8, -1.6, -0.3],
    [-0.8, -3.6, -0.2, -0.6, -0.1, -0.2, -0.1],
]
alone = [
    [-0.8, -0.9],
    [-0.8, -5.0, -0.7],
    [-0.8, -5.4, -0.4, -0.7, -0.1, -0.2, -0.1],
]
for how in ("sum", "mean", "gain"):
    scores = choice_scores(given, alone, how)
    print(f"{how:4}  {np.round(scores, 2)}  {animals[np.argmax(scores)]}")
```

```text output
sum   [-2.  -2.7 -5.6]  a dog
mean  [-1.  -0.9 -0.8]  a polar bear from the far north
gain  [-0.3  3.8  2.1]  a brown bear
```

### Rules

- The answers have different numbers of tokens, each at least one. They come as lists or as arrays.
- If two answers have the same score, the first one is taken.
- Any other `how` is a `ValueError`.

### Hints

<details>
<summary>Hint 1: answers of different lengths</summary>

Three lists of different lengths do not fit into one array. Compute the sum for each answer first. After that, everything has the shape $(K,)$.

</details>

<details>
<summary>Hint 2: what gain means</summary>

A difference of two logarithms is the logarithm of a ratio. How many times as likely has the question made this answer?

</details>

## Theory

### What each way measures

The sum is honest: $\ln p(\text{answer} \mid \text{question})$. But the same thought can be put into many words, and its probability is shared among all of these texts. A short and common one gets more of it than a long and exact one.

The mean compares the average surprise of a token. A name that begins with a surprising word and goes on by itself, such as "polar bear from the far north", has one expensive token and many that cost nothing. The more of those, the better its mean.

The gain compares the answer with itself:

$$\ln \frac{p(\text{answer} \mid \text{question})}{p(\text{answer})}$$

Words that are common everywhere lose their advantage. This is the *pointwise mutual information* of question and answer.

### What this means for results

The same model with the same questions can get 55 % in one way and 65 % in another. So a number in a table means little without the way it was made. A widely used program for such tests reports two numbers, one with the sum and one divided by the length in bytes. Bytes do not depend on the tokenizer.

## Explanation

Another way is to show all answers in the question, with a letter in front of each, and to ask for the letter. Then every answer is one token, and length plays no part. But the model has to understand this form, which small models often do not. And some prefer "A" whatever stands there. Large models are mostly tested like that.

The tokens of an answer have to be computed as they are in the whole text. If question and answer are split into tokens apart from each other, a word at the border can become other tokens, and all numbers are off a little.

## Afterwards

<details>
<summary>Why does a language model prefer short answers if one adds up the log-probabilities?</summary>

Every token adds a negative number. A longer text is less likely, even if each of its words fits well.

</details>

<details>
<summary>Two papers give different results for the same model in the same test with multiple choice. What may be the reason?</summary>

The way in which the answer is chosen: by the sum, by the mean for each token or byte, by what the question adds, or by a letter. Each prefers others.

</details>
