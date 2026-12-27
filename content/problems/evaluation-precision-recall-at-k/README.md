---
name: evaluation-precision-recall-at-k
title: Only the first ten count
tags: [search, evaluation, recommendation]
difficulty: Beginner
---

## Statement

Nobody looks at the fourth page of search results. To judge a search, or a shop that recommends things, ask only about the first $k$ places:

- *Precision at k*: which share of the first $k$ places holds something relevant?
- *Recall at k*: which share of everything relevant is among the first $k$?

Write `precision_at_k(ranked, relevant, k)` and `recall_at_k(ranked, relevant, k)`. `ranked` is the list of results, the best first. `relevant` is a list or a set of what would have been right. Both functions return a `float`.

### Example

Two of the first three results are relevant. The third relevant one, `z`, was not found at all.

```python
ranked, relevant = ["a", "b", "c", "d", "e"], {"a", "c", "z"}
for k in (1, 3, 5):
    p, r = precision_at_k(ranked, relevant, k), recall_at_k(ranked, relevant, k)
    print(k, round(p, 2), round(r, 2))
```

```text output
1 1.0 0.33
3 0.67 0.67
5 0.4 0.67
```

### Rules

- Precision divides by $k$, even if the list is shorter. A search that returns one right result where four places are free gets $\frac{1}{4}$.
- If nothing is relevant, the recall is 0. For a `k` of 0 or less, both are 0.
- No result comes up twice.

### Hints

<details>
<summary>Hint 1: counting</summary>

`ranked[:k]` also works if the list is shorter than $k$. How many of these are in `relevant`?

</details>

<details>
<summary>Hint 2: a list or a set</summary>

`item in relevant` goes through a list from the front each time. For a set, it takes one look, however large it is. You can make a set from either.

</details>

## Theory

### Which one matters depends on what comes next

If a person looks at the results, precision at 10 says how much rubbish they see. If the results are passed on, for instance to a language model that is to answer a question from ten documents, recall matters more: what is not among the ten cannot be used, while a superfluous document mostly does little harm.

As $k$ grows, recall can only rise, and precision usually falls. If there are only 2 relevant things, precision at 10 cannot be better than 0.2. So one should not compare its values between questions with few and with many right answers without saying so.

### What both of them ignore

They do not see the order *within* the first $k$: a hit in the first place counts as much as one in the tenth. Measures such as NDCG or the mean reciprocal rank weight the places.

## Explanation

The two functions share the counting, which stands in a helper function. Dividing by `len(ranked[:k])` in place of $k$ would reward a search that returns a single sure result and nothing else, and makes systems with lists of different lengths impossible to compare.

`relevant` becomes a set first. This makes each look fast, and it also removes doubles, which would otherwise make the denominator of the recall too large.

## Afterwards

<details>
<summary>What do precision at 10 and recall at 10 divide by?</summary>

Precision by 10, the number of places. Recall by the number of everything that would have been relevant.

</details>

<details>
<summary>You search documents for a language model that answers from them. Which of the two do you watch?</summary>

Recall. What is not among the first k cannot be in the answer, while a superfluous document mostly does little harm.

</details>
