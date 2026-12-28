---
name: evaluation-classification-hamming-loss
title: Say nothing, and be 98 % right (scores for several labels)
tags: [evaluation, classification, multilabel]
difficulty: Beginner
---

## Statement

An article can be about politics *and* sport. A model that gives tags has not one answer for each row, but one for each of 100 tags: yes or no. How do you score that? Most tags are a no, so a model that gives no tags at all is right in 98 % of all these answers. Three scores are in use, and they judge the silence differently.

`Y` is the truth and `P` the answers, both boolean tables $(N, L)$ with a column for each tag. Write three functions, each of which returns a `float`:

- `hamming_loss(Y, P)`: the share of all $N \cdot L$ entries that are wrong. Smaller is better.
- `exact_match(Y, P)`: the share of the rows in which *every* tag is right.
- `jaccard(Y, P)`: for each row, the number of tags that are in both sets, divided by the number of those that are in at least one of them. Then the mean over the rows.

### Example

Two hundred articles, 100 possible tags, two tags for each article. One model says nothing. One gets one of the two tags right and gives another one that is wrong. One finds both, and adds two that are wrong.

```python
def tags(*columns):
    table = np.zeros((200, 100), dtype=bool)
    table[:, list(columns)] = True
    return table

truth = tags(3, 7)
models = {"silent": tags(), "one": tags(3, 50), "both": tags(3, 7, 50, 51)}
for name, P in models.items():
    scores = (f(truth, P) for f in (hamming_loss, exact_match, jaccard))
    print(name, *(round(v, 2) for v in scores))
```

```text output
silent 0.02 0.0 0.0
one 0.02 0.0 0.33
both 0.02 0.0 0.5
```

The Hamming loss cannot tell the three apart.

### Rules

- A row without any true tag and without any answer is perfectly right: its Jaccard value is 1.
- No loops, and no warnings from NumPy. There is at least one row and one tag.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: sets as rows of yes and no</summary>

`Y & P` marks the tags in both sets, and `Y | P` those in at least one. Over which axis do you count?

</details>

<details>
<summary>Hint 2: nothing divided by nothing</summary>

For an empty row, both counts are 0. If you replace the denominator by 1 there, what does the fraction give, and what should it give?

</details>

## Theory

### What the silence costs

With $L$ tags of which $t$ are true, silence is wrong in $t$ of $L$ entries. The Hamming loss is $t / L$, and it shrinks with every tag that nobody needs. Add 900 tags that never occur, and every model gets ten times better. The Jaccard value does not change, because a tag that is neither true nor given is in neither of its two counts.

## Explanation

Each score fits a purpose. The exact match is right if the set is used as a whole, as with a list of ingredients that must be complete. It is merciless: with ten tags and 95 % right answers for each, only 60 % of the rows are perfect. The Jaccard value is the mean of what a reader sees in the single article. The Hamming loss is only useful to compare models on the same set of tags, and even then one should always write the loss of the silent model beside it.

A fourth way counts the hits, misses and false alarms of all entries together and computes the [micro F1](evaluation-classification-micro-macro-f1). Like Jaccard, it ignores the entries that are rightly empty.

Training has the same trouble as judging. With a [cross-entropy for each tag](classification-bce-loss), nearly all of the loss comes from the many rightful noes, and the model learns to be silent first. Weights for the rare yes, or a lower [threshold](evaluation-threshold-optimization) for each tag, help against that.

In scikit-learn the names are `hamming_loss`, `accuracy_score` (which means the exact match here, and surprises many) and `jaccard_score(..., average="samples")`. The last one gives 0 to an empty row, and warns.

## Afterwards

<details>
<summary>Why does a model that gives no tags have a small Hamming loss?</summary>

Nearly all entries of the table are a no, and it gets all of those right. The more tags there are, the smaller the loss.

</details>

<details>
<summary>What does the Jaccard value ignore that the Hamming loss counts?</summary>

Tags that are neither true nor given.

</details>

<details>
<summary>What does "accuracy" mean in scikit-learn if a row has several labels?</summary>

The share of the rows in which all labels are right at the same time.

</details>
