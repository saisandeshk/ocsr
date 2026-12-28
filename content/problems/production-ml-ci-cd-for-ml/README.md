---
name: production-ml-ci-cd-for-ml
title: Better on average, and worse for some (a gate for new models)
tags: [mlops, testing]
difficulty: Intermediate
---

## Statement

The new model is right in 91% of all cases, and the old one in 90%. So it goes out. A week later it turns out that it no longer understands questions in Spanish, which are 3% of all. The average had hidden it. Before a program goes out, tests decide whether it may. For a model, one needs the same: a gate that looks at more than one number.

A row is a dictionary. Each of the two models is a list with its answers, and `truth` is the list of the right ones. A *slice* is a part of the rows, given by a name and a function that says for a row whether it belongs to it.

Write `gate(rows, truth, old, new, slices, allowed)`. It returns the list of the reasons why the new model must not go out. If the list is empty, it may. The reasons, in this order:

1. If the new model is right less often than the old one over all rows: `("all", old accuracy, new accuracy)`.
2. For each slice, in the order of the dictionary: if the accuracy of the new model in it is lower than that of the old one by more than `allowed`, `(name, old accuracy, new accuracy)`.

### Example

Ten questions, and the new model is better by one of them.

```python
rows = [{"lang": "en", "n": n} for n in range(7)]
rows += [{"lang": "es", "n": n} for n in range(3)]
truth = [1] * 10
old = [1, 1, 0, 0, 0, 1, 1, 1, 1, 1]
new = [1, 1, 1, 1, 1, 1, 1, 1, 0, 0]
slices = {"english": lambda r: r["lang"] == "en",
          "spanish": lambda r: r["lang"] == "es",
          "french": lambda r: r["lang"] == "fr"}
print(sum(old), sum(new))
for name, before, after in gate(rows, truth, old, new, slices, allowed=0.1):
    print(f"{name}: {before:.0%} -> {after:.0%}")
```

```text output
7 8
spanish: 100% -> 33%
```

### Rules

- A slice without rows is no reason, and neither is an equal result.
- A row can belong to several slices, or to none.
- A drop by exactly `allowed` is allowed. Rounding errors in the last digits must not decide: compare with a tolerance of $10^{-9}$.
- There is at least one row.

### Hints

<details>
<summary>Hint 1: the same question, several times</summary>

A small function that takes the numbers of some rows and returns both accuracies serves for all rows as well as for each slice.

</details>

## Theory

### How an average hides something

If a slice has the share $s$ of the rows, and its accuracy falls by $d$, the average falls by $s \cdot d$. For 3% of the rows and a fall from 90% to 20%, that is 2 points. Being a little better at everything else covers it up. The smaller a group is, the less the average says about it, and small groups are often those who have no other choice.

### Small slices are noisy

A slice of 20 rows has an accuracy that moves by 5 points with every single row. If one asks for no loss at all in 50 such slices, nearly every model fails at one of them, by chance. So there is `allowed`, and it has to fit the size of the slices. For important small groups the better way is to collect more rows. How sure one can be of a number from few rows is a [question of its own](agentic-success-rate-confidence-interval).

## Explanation

The slices are functions and no columns, since the interesting ones are combinations: "long questions in Spanish", "customers in their first week". Good slices come from old mistakes. Whenever a model failed for a group in practice, this group becomes a slice and stays one, in the way in which a bug that was found becomes a test.

Two other kinds of tests belong into the same gate. In some cases every model has to be right, such as "how do I cancel?", and one mistake is enough to stop it. And some changes must not change the answer, such as [another name or a typo](production-synthetic-data-adversarial-variants).

A gate does not replace a careful start in the real world. What it lets through goes first [to a small share of the users](production-ml-canary-deployment).

## Afterwards

<details>
<summary>A new model is better on average. Why is that not enough to replace the old one?</summary>

It can be much worse for a small group. If the group has 3% of the rows, the average hardly shows it.

</details>

<details>
<summary>Where do good slices for testing a model come from?</summary>

From groups for whom it matters, and from old mistakes: each group for which a model has failed once becomes a slice.

</details>
