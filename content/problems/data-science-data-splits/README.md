---
name: data-science-data-splits
title: Nobody on both sides (group folds)
tags: [validation, data-leakage]
difficulty: Intermediate
---

## Statement

A hospital has 5,000 X-ray images of 900 patients, and the model shall work for *new* patients. If the rows are shuffled and split, nearly every patient has images on both sides. The model can recognize the ribs instead of the illness, and the validation score is far too good. The split has to be a rehearsal of the real use, so all rows of one patient go to the same side.

Write `group_folds(groups, k)`. `groups` is an array of $N$ labels, one per row. Return an integer array with the fold, 0 to $k - 1$, of each row. All rows of a group get the same fold, and the folds should be about equally large. Do it like this:

1. Take the groups one after the other, from the one with the most rows to the one with the fewest.
2. Put each into the fold that has the fewest *rows* so far.

### Example

Two patients have many images, and four have few.

```python
patients = np.array(list("aaaaaabbbbbccdde") + ["f"])
fold = group_folds(patients, 3)
print(fold)
print(np.bincount(fold))
```

```text output
[0 0 0 0 0 0 1 1 1 1 1 2 2 2 2 2 1]
[6 6 5]
```

### Rules

- Of several groups with the same size, the one that appears first in `groups` goes first. Of several folds with equally few rows, the one with the lowest number is taken.
- If there are fewer groups than folds, one fold would stay empty: raise a `ValueError`.
- The labels can be texts or numbers, and the rows of a group need not stand together.

### Hints

<details>
<summary>Hint 1: count first</summary>

`collections.Counter` counts the rows of each group, and its `most_common()` lists the groups from the largest to the smallest. Groups of the same size keep the order in which they were first seen.

</details>

<details>
<summary>Hint 2: what to remember about the folds</summary>

One number per fold is enough: how many rows it has so far. `np.argmin` returns the first of several smallest ones.

</details>

## Theory

### Which split fits which question?

Ask what will be new about the rows that the model meets in use.

| In use, it meets | Split by |
| --- | --- |
| more rows of the same kind | chance, with [equal shares of rare classes](math-stratified-sampling) |
| new patients, customers, authors | group |
| tomorrow | time: train on the past, validate on what comes after |

If two of these are true, both rules apply.

### Why the large groups go first

Think of packing boxes. Whoever begins with the large pieces can fill the gaps with the small ones. In the other order, a large piece at the end makes one box overflow. This rule has a name, *longest processing time first*, and the largest fold is never more than a third above the best possible one.

## Explanation

The folds are equal in rows only as far as the groups allow. If one patient has half of all images, one fold will be half of the data, and no method can change that.

`sklearn.model_selection.GroupKFold` works in the same way. The group is often not the one that you see first: the same patient under two numbers, the same photo in two sizes, five versions of the same text. Look for near copies before you believe a very good score.

Expect the score to fall when you go from a random split to groups. It was not worse before. It was measured wrongly.

## Afterwards

<details>
<summary>When does a random split give a score that is too good?</summary>

When rows belong together, such as several images of one patient, and the model will meet new patients in use. Then it can recognize the patient instead of the illness.

</details>

<details>
<summary>How do you choose the way to split?</summary>

Ask what will be new in use: rows, groups or time. The validation rows have to differ from the training rows in the same way.

</details>
