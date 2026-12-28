---
name: math-one-hot-encoding
title: Words become columns
tags: [machine-learning, preprocessing]
difficulty: Beginner
---

## Statement

A model calculates, and with "Berlin", "Rome" and "Oslo" one cannot calculate. Numbering them, 0, 1, 2, would claim that Rome lies between the others and that Oslo is twice Rome. *One-hot encoding* gives each word a column of its own, with a 1 where the word stands and 0 elsewhere.

```text
            Berlin  Oslo  Rome
Rome           0      0     1
Berlin         1      0     0
Paris          0      0     0       never seen before
```

The columns must mean the same thing forever. If a new table without "Oslo" came in and the columns were made anew, "Rome" would move to column 1, and the model would take every Roman for a Norwegian. So the list of words is learned once, from the training data, and then only used.

Write two functions.

`learn_words(column, least=1)` returns the list of all different words in the column that come up at least `least` times, in alphabetical order.

`encode(column, words)` returns a table $(N, \text{len(words)})$ of floats, with a 1 in the column of each word. A word that is not in the list gets a row of zeros.

### Example

```python
words = learn_words(["Rome", "Oslo", "Berlin", "Rome"])
print(words)
print(encode(["Rome", "Berlin", "Paris"], words))
print(learn_words(["Rome", "Oslo", "Berlin", "Rome"], least=2))
```

```text output
['Berlin', 'Oslo', 'Rome']
[[0. 0. 1.]
 [1. 0. 0.]
 [0. 0. 0.]]
['Rome']
```

### Rules

- An unknown word is no error: new data always bring one sooner or later.
- With an empty column, the table has 0 rows and still all of its columns.
- Look up each word in one step, not by going through the whole list.

### Hints

<details>
<summary>Hint 1: from a word to its column</summary>

A dict from each word to its place in the list answers in one step. What does `get` return for a word that is not there?

</details>

<details>
<summary>Hint 2: counting words</summary>

`collections.Counter` counts anything. Which of the words are frequent enough?

</details>

## Theory

### What a linear model makes of it

Each column gets a weight of its own: so much more for Rome, so much less for Oslo. The model has a separate opinion about each word, and the numbers do not pretend an order that is not there.

Together, the columns of all words add up to 1 in every row, which is the same as the column for the bias. For linear regression without any price on the weights, this makes the answer ambiguous, and one leaves out one of the words. With a price, and for all other models, one keeps them all.

### Rare words

A column for a word that came up once learns from one row, and mostly by heart. `least` puts all rare words together: they get a row of zeros, like the unknown ones. This has a pleasant side effect. The model learns during the training what "none of the words I know" means, and is not surprised by it later.

With a hundred thousand different words, the table is almost only zeros. Then one stores it as a sparse matrix, or learns a short vector for each word, an [embedding](seq-embeddings-token-embedding-lookup). An embedding is exactly this table times a matrix of weights.

## Explanation

The dict makes each look independent of the number of words. `words.index(word)` would go through the list for each row, and with a million rows and ten thousand words this is the difference between a second and an hour.

`sorted` makes the order the same in every run. The order of a `set` of texts changes from one start of Python to the next, and with it the meaning of the columns: a model that was saved yesterday would read nonsense today.

In scikit-learn: `OneHotEncoder(handle_unknown="ignore", min_frequency=2)`. Without the first argument, an unknown word stops the program. `pd.get_dummies` makes the columns anew from each table that it gets, and is meant for looking at data, not for models.

## Afterwards

<details>
<summary>Why not number the cities 0, 1, 2 for a linear model?</summary>

The numbers would claim an order and distances that do not exist. With one column each, every city has a weight of its own.

</details>

<details>
<summary>What do you do with a word that did not come up in the training data?</summary>

Give it a row of zeros. The columns must not change, or all weights would belong to the wrong words.

</details>
