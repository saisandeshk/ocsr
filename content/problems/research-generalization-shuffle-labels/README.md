---
name: research-generalization-shuffle-labels
title: Labels that mean nothing
tags: [generalization, experiments]
difficulty: Beginner
---

## Statement

In 2017, Zhang and others trained a normal image network on labels that had been drawn at random. It learned all 50,000 of them. There was nothing to understand in these labels, so the network must have learned them by heart. Since then, one cannot say that such networks generalize because they are too small to memorize.

The experiment has a dial: the share of the labels that is replaced by random ones. Write `corrupt(y, share, classes, rng)`. `y` holds $N$ labels from 0 to `classes - 1`. Each label is replaced, independently of the others and with the probability `share`, by one that is drawn evenly from *all* classes. Return the pair `(noisy, replaced)`: the new labels, and a boolean array that says which ones were replaced.

Then write `expected_agreement(share, classes)`: which share of the new labels still equals the old ones, on average.

### Example

```python
y = np.random.default_rng(0).integers(0, 10, 50_000)
for share in (0.0, 0.5, 1.0):
    noisy, replaced = corrupt(y, share, 10, np.random.default_rng(1))
    right = (noisy == y).mean()
    print(replaced.mean().round(3), right.round(3), expected_agreement(share, 10))
```

```text output
0.0 1.0 1.0
0.5 0.55 0.55
1.0 0.099 0.1
```

Even with all labels replaced, a tenth of them is right.

### Rules

- A replaced label may get its old value again by chance. It still counts as replaced.
- All randomness comes from `rng`. `y` is not changed, and `noisy` has the type of `y`.
- `share=0` replaces nothing, and `share=1` everything.

### Hints

<details>
<summary>Hint 1: two draws for each label</summary>

One number decides whether the label is replaced, another one by which class. Both can be drawn for all $N$ labels at once.

</details>

<details>
<summary>Hint 2: how a label can still be right</summary>

In two ways: it was not replaced, or it was, and the draw hit the old class. How probable is each?

</details>

## Theory

### The share that stays right

A label stays with the probability $1 - s$. If it is replaced, it hits its old class with the probability $1/K$. Together:

$$1 - s + \frac{s}{K} = 1 - s\left(1 - \frac1K\right)$$

For $s = 1$, that is $1/K$, as good as guessing. This number is also the best that any model can reach on *new* rows with noisy labels, and the best training accuracy of a model that has understood the classes and learned nothing by heart. If the training accuracy is above it, the model has memorized something.

### Shuffling is another experiment

One could also shuffle the labels. Then each class keeps its exact number of rows, and the labels are not independent of each other. For the question "can it memorize?", both do. For a dial from 0 to 1, replacing is simpler.

## Explanation

`np.where(replaced, random, y)` takes one or the other for each place. The random classes are drawn for all rows, also for those that keep theirs. That costs nothing, and it has an advantage: which class a row *would* get does not depend on the others.

The mask is worth returning. With it one can measure the accuracy on the true and on the replaced labels separately. A network learns the true ones first and the others later, and this can be seen only if one knows which are which.

A frequent mistake in reports is to say "20 % wrong labels" when 20 % were replaced. With ten classes, only 18 % are wrong.

## Afterwards

<details>
<summary>What did the experiment with random labels show?</summary>

Usual networks can learn a whole training set by heart, even if the labels have nothing to do with the images. That they generalize is not because they are too small to memorize.

</details>

<details>
<summary>30 % of the labels are replaced by random ones from 10 classes. How many are wrong?</summary>

27 %. A tenth of the replaced ones hits the old class again.

</details>
