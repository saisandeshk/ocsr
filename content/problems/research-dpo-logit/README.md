---
name: research-dpo-logit
title: Does the longer answer always win?
tags: [preferences, data, evaluation]
difficulty: Intermediate
---

## Statement

People were shown two answers and chose one. In 65 % of the pairs, they chose the longer one. Is it better because it says more, or does it only look like more work? A model that is trained on such data does not ask. It learns the simplest thing that explains the votes: write more. After the training, its answers are twice as long, and not better.

One can measure this before the training, and take it out of the data.

A pair is a dict with `"chosen"` and `"rejected"`, two answers as lists of tokens.

- `longer_wins(pairs)` returns the share of pairs in which the chosen answer is the longer one, among the pairs whose answers differ in length. If there are none, return `None`.
- `balanced(pairs, width)` throws out pairs, until length says nothing any more. Sort the pairs into groups by how much the lengths differ: group 0 for differences from 1 to `width`, group 1 for those from `width` $+ 1$ to $2 \cdot$ `width`, and so on. In each group, there are pairs in which the longer answer won, and pairs in which the shorter one won. Keep the same number of both, as many as the rarer kind has, and of the other kind the first ones. Pairs with equal lengths always stay. Return the pairs that are kept, in their old order.

### Example

Five pairs, written as the lengths of both answers. The longer one wins three of four times. The pair with the large difference has no counterpart and has to go.

```python
lengths = [(9, 5), (30, 4), (6, 8), (7, 4), (5, 5)]
pairs = [{"chosen": ["w"] * c, "rejected": ["w"] * r} for c, r in lengths]
print(longer_wins(pairs))
kept = balanced(pairs, width=5)
print([(len(p["chosen"]), len(p["rejected"])) for p in kept], longer_wins(kept))
```

```text output
0.75
[(9, 5), (6, 8), (5, 5)] 0.5
```

### Rules

- `width` is a whole number of at least 1.
- After balancing, `longer_wins` gives 0.5, or `None` if only pairs of equal length are left.
- `pairs` and its dicts are not changed, and the kept ones are the same objects.

### Hints

<details>
<summary>Hint 1: the number of the group</summary>

With `width` 5, the differences 1 to 5 belong to group 0 and 6 to 10 to group 1. Which whole-number division gives this?

</details>

<details>
<summary>Hint 2: two passes</summary>

In the first pass, count for each group how often the longer and the shorter one have won. In the second one, you know how many of each kind may stay, and count them down.

</details>

## Theory

### Why not only make both kinds equally frequent

Suppose that the longer answer wins mostly by a few words, and the shorter one mostly by hundreds. If the two kinds are equally frequent *in total*, a model can still learn "a little longer is good, much longer is bad". Within groups of a similar difference, that is not possible: at every distance, both win equally often.

This is called *matching*, and it is how one compares things that nobody could assign at random. In medicine, a patient who took the drug is compared with one of the same age who did not.

### What is left in the votes

After balancing, the length cannot explain any vote. What a model learns from the rest has to be something else. Perhaps it is what one wanted: that an answer is right, clear, polite. Perhaps it is the next shortcut, such as lists and bold headings. The same method works for each of them.

## Explanation

Throwing data away hurts. The other ways are to give pairs a weight, to take the length off the [reward](lm-reward-model-loss) as a penalty, or a loss that divides by the [length](lm-preference-loss-variants). All of them need the first function, to see whether there is a problem at all.

A share of 0.65 does not prove that people are fooled. Longer answers often *are* better. So one also looks at how the length and the votes go together for answers that experts have checked.

The same number is worth computing *after* the training, for the answers of the new model against those of the old one. If the new one wins 60 % of its duels and is longer in 90 % of them, it has not learned what one thinks.

## Afterwards

<details>
<summary>How can one tell whether a model was trained to write longer instead of better?</summary>

By how often the longer answer wins in the training data, and by the length of its answers before and after. If both rise together with the votes, length is part of the explanation.

</details>

<details>
<summary>Why does one balance the data within groups of a similar difference in length?</summary>

Otherwise the size of the difference could still tell which answer won. Within a group, longer and shorter ones win equally often.

</details>
