---
name: evaluation-classification-cohens-kappa
title: They agree in 90 % of the cases, and that is nothing (Cohen's kappa)
tags: [evaluation, statistics, annotation]
difficulty: Intermediate
---

## Statement

Before a model can learn from labels, people have to write them. To find out whether the task is clear, one lets two people label the same rows. They agree in 90 % of the cases. Is that good? If both say "harmless" 95 times out of 100 without looking, they agree in about 90 % by chance. *Cohen's kappa* asks which part of the way from chance to perfect was covered:

$$\kappa = \frac{p_o - p_e}{1 - p_e}, \qquad p_e = \sum_k p_k\, q_k$$

$p_o$ is the share of rows on which both agree. $p_k$ and $q_k$ are how often the first and the second person used the label $k$, as shares. So $p_e$ is the agreement of two people who draw their labels at random with these shares.

For *grades*, not all disagreements are alike. A 4 instead of a 5 is nearly right, and a 1 is far off. The *weighted* kappa compares the mean squared difference of the two grades with that of chance:

$$\kappa_w = 1 - \frac{\text{mean of } (a_n - b_n)^2}{\sum_{i,j} p_i\, q_j\, (i - j)^2}$$

- `kappa(a, b)` returns $\kappa$ as a `float`. `a` and `b` are $(N,)$, with labels of any kind.
- `weighted_kappa(a, b)` returns $\kappa_w$ as a `float`. Here the labels are numbers.

### Example

Two people read the same 100 comments and look for insults. They agree in 90 cases, and on not a single insult. Then two teachers with the grades 1 to 5, who agree exactly in only half of the cases, and never differ by more than one grade.

```python
a, b = np.zeros(100, dtype=int), np.zeros(100, dtype=int)
a[:5], b[5:10] = 1, 1
print((a == b).mean(), round(kappa(a, b), 2))
one = np.array([1, 2, 3, 4, 5, 1, 2, 3, 4, 5])
two = np.array([1, 2, 3, 4, 5, 2, 3, 4, 5, 4])
print((one == two).mean(), np.round([kappa(one, two), weighted_kappa(one, two)], 2))
```

```text output
0.9 -0.05
0.5 [0.37 0.86]
```

### Rules

- If both people used only one label, and the same one, the denominators are 0. Return 1 then.
- Grades can come in a small type such as `np.uint8`, in which $3 - 5$ is 254. The result must be right all the same.
- There is at least one row. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: labels that only one of them used</summary>

$p_k q_k$ is 0 if one of the two never used $k$. So it is enough to go through the labels of one person.

</details>

<details>
<summary>Hint 2: chance without a table</summary>

The double sum in $\kappa_w$ is the mean of $(a_i - b_j)^2$ over *all* pairs of rows, also over those that do not belong together. `a[:, None] - b` gives them all.

</details>

## Theory

### Why the shares are multiplied

If the first person says $k$ in the share $p_k$ of the rows, and the second one in the share $q_k$, and if they have nothing to do with each other, then both say $k$ in the share $p_k q_k$. Added up over all labels, this is the agreement by chance.

With 95 % "harmless" on both sides, that is $0.95^2 + 0.05^2 = 0.905$. The 90 % of the example are *less* than chance, so $\kappa$ is slightly negative.

### Weighted kappa is a kind of correlation

Divide the mean squared difference into its parts, and it turns out that $\kappa_w = \frac{2\, \text{Cov}(a, b)}{\text{Var}(a) + \text{Var}(b) + (\bar a - \bar b)^2}$. This is the correlation, reduced if one of the two is stricter than the other, or uses the scale more widely.

## Explanation

Rules of thumb say that above 0.6 is good and above 0.8 very good. Read them with care, because $\kappa$ depends on how frequent the labels are. The same two people, with the same care, get a lower $\kappa$ if the thing they look for is rarer. This is called the *paradox of kappa*. So always give the agreement and the table of counts as well.

What do you do if it is low? Do not collect more labels. Read the rows on which the two disagree. In most cases the instructions leave something open, and the two answered different questions.

No model can agree with one person better than people agree with each other, or only by learning this person's habits. So $\kappa$ between people is the ceiling for the model.

Today the second person is often a language model that judges the answers of another one. The question is the same, and so is the measure. If the judge calls 95 % of all answers good, an agreement of 90 % [means nothing](agentic-guardrails-llm-judge-harness).

`cohen_kappa_score` in scikit-learn has both, the second one as `weights="quadratic"`. It returns `nan` where we return 1.

## Afterwards

<details>
<summary>Two people agree in 90 % of the cases. When is that worthless?</summary>

When one label is so frequent that two people who draw at random would agree as often.

</details>

<details>
<summary>What does the weighted kappa do that the ordinary one does not?</summary>

It counts a disagreement by its size. A 4 instead of a 5 is a small one, a 1 instead of a 5 a large one.

</details>

<details>
<summary>What do you do first when two people hardly agree?</summary>

Read the rows on which they differ, and make the instructions clearer. More labels of this kind do not help.

</details>
