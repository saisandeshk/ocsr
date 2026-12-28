---
name: production-synthetic-data-eval-failures-to-training-set
title: Learned, or learned by heart? (failures as training data)
tags: [evaluation, data]
difficulty: Intermediate
---

## Statement

A model fails in 40 of 200 test cases. These 40 are the best training data there is, for they show what it cannot do. So they go into the training. The next test shows 198 of 200, and everybody is happy. But the model had seen the solutions. Perhaps it can do the same kind of task now, and perhaps it knows 40 answers by heart. From the test alone nobody can tell any more.

The way out is to train with only a part of the failures, and to look at the rest.

Write two functions. A case is a dictionary with an `"id"` and a `"kind"`, such as `"dates"` or `"sums"`.

- `divide(failures, share)` returns the pair of the ids that go into the training and the ids that are held back. Of each kind with $n$ failures, the first $\lfloor n \cdot \text{share} \rfloor$ go into the training. Both lists keep the order of `failures`.
- `verdict(before, after, trained)` compares two test runs. `before` and `after` lead from each id to whether the case was right. `trained` is the set of ids that went into the training. The result is a dictionary with three shares:

| name | what is counted |
| --- | --- |
| `"by heart"` | of the failures that were trained, how many are right now |
| `"learned"` | of the failures that were held back, how many are right now |
| `"forgotten"` | of the cases that were right before, how many are wrong now |

### Example

```python
failures = [{"id": i, "kind": k} for i, k in
            [(3, "dates"), (4, "sums"), (7, "dates"), (8, "dates"), (9, "dates")]]
train, held = divide(failures, share=0.5)
print(train, held)

before = {i: i not in (3, 4, 7, 8, 9) for i in range(1, 11)}
after = {**before, 3: True, 7: True, 8: True, 10: False}
print(sum(before.values()), sum(after.values()))
print(verdict(before, after, set(train)))
```

```text output
[3, 7] [4, 8, 9]
5 7
{'by heart': 1.0, 'learned': 0.3333333333333333, 'forgotten': 0.2}
```

### Rules

- A share for which there is nothing to count is `None`.
- `before` and `after` have the same ids. A trained case that was right before counts for `"forgotten"` only.
- `share` lies between 0 and 1. The tests have only values for which $n \cdot \text{share}$ is exact.

### Hints

<details>
<summary>Hint 1: count twice</summary>

First count how many failures each kind has. Then go through the list again, and take one as long as its kind has not had its number yet.

</details>

<details>
<summary>Hint 2: one helper for three shares</summary>

All three have the same form: of these ids, how many have this value in `after`? With no ids, it is `None`.

</details>

## Theory

### A test is used up by looking

A test case says something about new tasks only as long as the model has not learned from it. This happens faster than one thinks. Even somebody who only reads the failures and changes the wording of the request until they work has trained on them. So good teams have two sets: one for daily work, and one that is touched seldom.

### How to read the three numbers

If "by heart" and "learned" are both high, the model can do something new. If the first is high and the second low, it knows the answers and nothing else. More examples of the kind are needed then, not more rounds.

"Forgotten" is what one tends to overlook. Whoever trains only with failures shows the model a strange world, in which everything it did well does not occur. It then gets worse there. So one mixes in cases that were right.

## Explanation

The test in the example rises from 5 to 7 of 10. Both trained cases are right now, and of the three that were held back one is. One that was right before is wrong. The new score alone tells nothing of this.

A kind with a single failure goes to the held back ones, since half of one is rounded down. For training it is of no use alone anyway. One writes, or lets a model write, twenty similar cases, checks them, and trains with those. The original one stays in the test.

Cases that resemble each other belong on the same side. If the held back one is the trained one with another date, then "learned" is only "by heart" in disguise.

## Afterwards

<details>
<summary>A model is trained with the cases that it got wrong in the test. What is the matter with its next result in this test?</summary>

It has seen the solutions. One cannot tell whether it has learned the kind of task or the answers. Some of the failures must be held back.

</details>

<details>
<summary>What can happen if one trains only with what went wrong?</summary>

The model forgets what it could do. So one mixes in cases that were right, and counts how many of the old ones are wrong afterwards.

</details>
