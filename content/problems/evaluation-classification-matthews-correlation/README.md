---
name: evaluation-classification-matthews-correlation
title: The score that no lazy model can flatter (Matthews correlation)
tags: [evaluation, classification, numerics]
difficulty: Intermediate
---

## Statement

95 of 100 patients in a clinic are ill. A test says "ill" to everybody. It is right in 95 % of the cases, and its F1 is 0.97. It knows nothing. F1 looks only at the class that is called positive, and never at the five healthy people whom it frightened. The *Matthews correlation coefficient* uses all four boxes:

$$\text{MCC} = \frac{TP \cdot TN - FP \cdot FN}{\sqrt{(TP + FP)(TP + FN)(TN + FP)(TN + FN)}}$$

It is 1 if everything is right, 0 if the answers have nothing to do with the truth, and $-1$ if everything is the wrong way around. It is high only if the model does well on *both* classes.

- `f1(labels, predictions)` returns $\frac{2\,TP}{2\,TP + FP + FN}$ as a `float`.
- `mcc(labels, predictions)` returns the coefficient as a `float`.

Both arrays are $(N,)$ with 0 and 1, where 1 is the positive class.

### Example

The test that says "ill" to everybody, and one that really looks. Then the same with the names of the classes exchanged: who calls the healthy ones positive?

```python
truth = np.repeat([1, 0], [95, 5])
lazy = np.ones(100, dtype=int)
real = truth.copy()
real[:10] = 0
real[95] = 1
for name, answers in (("lazy", lazy), ("real", real)):
    for score in (f1, mcc):
        both = score(truth, answers), score(1 - truth, 1 - answers)
        print(name, score.__name__, np.round(both, 2))
```

```text output
lazy f1 [0.97 0.  ]
lazy mcc [0. 0.]
real f1 [0.94 0.42]
real mcc [0.44 0.44]
```

### Rules

- If a denominator is 0, the result is 0, for both functions. That is the case if one of the classes occurs only in the truth or only in the answers, or in neither.
- It must work for a million rows. There, the product under the root has 23 digits, and no whole number of NumPy can hold it.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which product is too large?</summary>

A 64-bit integer ends at about $9 \cdot 10^{18}$, and NumPy goes on without an error, with a wrong number. A `float` goes much farther. At which point do you change over?

</details>

<details>
<summary>Hint 2: it is a correlation</summary>

There is a second way. The MCC is the ordinary correlation of the two columns of zeros and ones.

</details>

## Theory

### Why it is a correlation

Take the two columns as numbers 0 and 1. The correlation is the covariance divided by the two standard deviations. The mean of the products is $TP/N$, and the means of the columns are $\frac{TP + FN}{N}$ and $\frac{TP + FP}{N}$. So the covariance is

$$\frac{TP}{N} - \frac{(TP + FN)(TP + FP)}{N^2} = \frac{TP \cdot TN - FP \cdot FN}{N^2}$$

if one puts in $N = TP + TN + FP + FN$ and multiplies out. The variance of a column of zeros and ones with the share $p$ is $p(1-p)$, and the two of them give the four factors under the root.

A correlation does not change if both columns are turned around, from $x$ to $1 - x$. So it does not matter which class is called positive.

## Explanation

F1 of the lazy test is 0.97 or 0, depending on who is called positive. A number that changes so much with a name has to be reported together with the name. MCC gives 0 both times.

The real test gets an F1 of 0.94, *below* that of the lazy one, and an MCC of 0.44. Is 0.44 bad? With five healthy people, ten ill people taken for healthy ones are many: of the 14 that it calls healthy, only 4 are. MCC notices this and F1 does not.

The overflow is a real trap. Four factors of 500,000 give $6 \cdot 10^{22}$. With whole numbers of NumPy, the result is a random number, perhaps a negative one, and the root is `nan`. Python's own whole numbers have no limit. So the bug appears only if the counts come from `np.sum`, and only with large test sets, and never in the example with 100 rows.

For more than two classes, there is a version with the whole table of counts, which `matthews_corrcoef` in scikit-learn computes. If one kind of mistake costs more than the other, MCC is not the right measure: it treats both classes alike.

## Afterwards

<details>
<summary>What does F1 not look at?</summary>

At the negative cases that were recognized as negative. If most cases are positive, a model that always says yes gets a high F1.

</details>

<details>
<summary>What does the Matthews correlation give a model that always gives the same answer?</summary>

0, whatever the shares of the classes are.

</details>

<details>
<summary>Why can the formula go wrong with a million rows?</summary>

The product of the four sums is larger than a 64-bit whole number. NumPy goes on with a wrong number and without a message.

</details>
