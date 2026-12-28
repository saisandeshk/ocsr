---
name: evaluation-classification-balanced-accuracy
title: 99 percent right here, and 70 percent there (balanced accuracy)
tags: [evaluation, classification]
difficulty: Beginner
---

## Statement

A test for an illness is tried on 10,000 people from the street, of whom 1 percent are ill. A program that says "healthy" to everybody is right in 99 percent of the cases. In a hospital, where 30 percent are ill, the same program is right in 70 percent. So the accuracy says as much about the people as about the program.

What belongs to the program alone is how often it is right *within each class*: this is called the *recall* of the class. From the recalls, one can calculate the accuracy for any mixture of classes. If one takes a mixture in which all classes are equally frequent, it is the *balanced accuracy*.

Write three functions.

- `recalls(y_true, y_pred)` returns a dictionary from each class that occurs in `y_true` to the share of its cases that were predicted as this class. The classes are in ascending order.
- `accuracy_in(recall, shares)` returns the accuracy that the same program has among other people. `shares` is a dictionary with the share of each class among them. The shares add up to 1.
- `balanced_accuracy(y_true, y_pred)` returns the mean of the recalls.

### Example

```python
truth = np.array(["ill"] * 100 + ["well"] * 9900)
lazy = np.full(10_000, "well")
useful = np.array(["ill"] * 90 + ["well"] * 10 + ["ill"] * 990 + ["well"] * 8910)
for name, guess in (("lazy", lazy), ("useful", useful)):
    r = recalls(truth, guess)
    print(f"{name}: street {np.mean(guess == truth):.2f},"
          f" hospital {accuracy_in(r, {'ill': 0.3, 'well': 0.7}):.2f},"
          f" balanced {balanced_accuracy(truth, guess):.2f}, recalls {r}")
```

```text output
lazy: street 0.99, hospital 0.70, balanced 0.50, recalls {'ill': 0.0, 'well': 1.0}
useful: street 0.90, hospital 0.90, balanced 0.90, recalls {'ill': 0.9, 'well': 0.9}
```

### Rules

- A class that occurs only in `y_pred` has no recall, and does not count.
- `shares` has the same classes as `recall`, or fewer. A class without a share has the share 0.
- The values of the dictionary are ordinary floats, and its keys come from `y_true.tolist()`. There is at least one case.

### Hints

<details>
<summary>Hint 1: one class at a time</summary>

`y_pred[y_true == c]` are the predictions for all cases of the class `c`. How many of them are `c`?

</details>

<details>
<summary>Hint 2: a new mixture</summary>

Among new people, the share of the ill who are recognized stays the same. Only there are more of them.

</details>

## Theory

### A mean with weights

If the class $c$ has the share $\pi_c$ and the recall $r_c$, then $\pi_c \cdot r_c$ of all people belong to it and are recognized. Together:

$$\text{accuracy} = \sum_c \pi_c \, r_c$$

The usual accuracy takes the shares that the test data happen to have. The balanced one takes $1/C$ for each of $C$ classes. A program that always says the same has the recall 1 for one class and 0 for all others, so its balanced accuracy is $1/C$, whatever the mixture is. This is the same as guessing.

### Is balanced better?

It is fair to the classes, and that is a decision, too. It says that finding one ill person is worth as much as recognizing 99 healthy ones. If the costs are known, they should be the weights. And a balanced accuracy of 0.9 does not say how many alarms are false: on the street, the useful program raises 1,080 alarms, and 990 of them are wrong.

## Explanation

That the recalls stay the same is an assumption. The people in the hospital may be more severely ill, and those are easier to recognize. Then the recall is higher there. It holds if only the numbers change, and not what the cases of a class look like.

For two classes, the recalls are called *sensitivity* and *specificity*. For more classes, the balanced accuracy is the same as the *macro-averaged recall*.

In scikit-learn it is `balanced_accuracy_score`. A class that is missing in the truth is left out there as well, with a warning.

[Matthews' correlation](evaluation-classification-matthews-correlation) is another number that a lazy program cannot flatter. It looks at false alarms as well.

## Afterwards

<details>
<summary>Why can the accuracy of the same model be 99 percent in one place and 70 percent in another?</summary>

It is a mean of the recalls, weighted with how frequent each class is. With another mixture of people, the same model has another accuracy.

</details>

<details>
<summary>What is the balanced accuracy of a model that always predicts the same class?</summary>

One divided by the number of classes, however rare or frequent the class is.

</details>
