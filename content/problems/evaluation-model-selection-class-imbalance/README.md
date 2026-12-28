---
name: evaluation-model-selection-class-imbalance
title: Deal the rare ones evenly (stratified folds)
tags: [validation, cross-validation, class-imbalance]
difficulty: Intermediate
---

## Statement

Of 1,000 payments, 8 are fraud. If you deal the rows into 5 parts at random, one part can end up with 4 of the 8 and another one with none. On the latter, no model can show whether it finds fraud, and the scores jump from part to part for no other reason. So the classes are dealt one by one, like a deck of cards that was sorted by suit first.

Write `stratified_folds(labels, k, seed=None)`. `labels` is an array `(N,)` of numbers or of texts. The result is `(N,)`: the part, 0 to `k - 1`, that each row belongs to.

- The rows of a class are spread as evenly as possible: for each class, the numbers of its rows in two parts differ by 1 at most.
- The parts are as equally large as possible too: their sizes also differ by 1 at most.
- Which rows of a class go into which part is random.

### Example

Three rare rows among 12, the last three. Every part gets 4 rows, and one of them is rare.

```python
labels = np.array(["ok"] * 9 + ["fraud"] * 3)
folds = stratified_folds(labels, 3, seed=0)
print(folds)
print(np.bincount(folds), folds[labels == "fraud"])
```

```text output
[1 1 0 2 0 0 1 2 2 1 2 0]
[4 4 4] [1 2 0]
```

### Rules

- The first two conditions hold at the same time. If every class puts its extra rows into the first parts, and there are 20 classes, part 0 gets 20 rows more than the last one.
- If a class has fewer than `k` rows, a part would go without it: raise a `ValueError`.
- The same `seed` gives the same result, and `None` another one each time. `labels` stays as it was.

### Hints

<details>
<summary>Hint 1: how cards are dealt</summary>

Sort the deck by suit and shuffle within each suit. Then deal: one card to each player in turn. How many hearts does each player get? How many cards?

</details>

<details>
<summary>Hint 2: the place in the deck decides</summary>

If the rows are laid out in the order of the deck, the part of the card at place `i` is a short formula. How do you write the results back to the rows that the cards came from?

</details>

## Explanation

`order` holds the row numbers sorted by class and shuffled within each. `folds[order] = np.arange(N) % k` deals and writes the result to the right rows in one line. Indexing on the left side of an assignment is the inverse of picking with the same numbers on the right.

Why are both conditions met? The cards of one class stand next to each other in the deck. In any run of $n$ consecutive numbers, the remainders $0$ to $k-1$ take turns, so each of them occurs $\lfloor n/k \rfloor$ or $\lceil n/k \rceil$ times. That is the first condition. The whole deck is such a run as well, and that is the second one. It works because the dealing does not start again at player 0 with each suit, but goes on where the last one stopped.

If a class is so rare that it does not even give one row to each part, no way of dealing helps. Then one takes fewer parts, or repeats the whole thing with several seeds and takes the mean.

Dealing evenly also makes the score calmer for classes that are not rare. If you only need a single split, hold one of the parts back. It is the default for classifiers in scikit-learn: `cross_val_score` uses `StratifiedKFold` when it sees class labels. For numbers in place of classes, one sorts them into a few bins and deals by bin.

Even parts are only half of the matter. With 8 frauds in 1,000, a model that never says fraud is right in 99.2% of the cases. Which score to look at is [another question](evaluation-classification-average-precision).

## Afterwards

<details>
<summary>Why are the classes dealt one by one in cross-validation?</summary>

A rare class can otherwise be missing in a part, and the scores of the parts then differ for no other reason than chance.

</details>

<details>
<summary>How do you deal several classes so that the parts also have the same size?</summary>

Sort by class, shuffle within each, and deal in turns without starting over at a new class.

</details>
