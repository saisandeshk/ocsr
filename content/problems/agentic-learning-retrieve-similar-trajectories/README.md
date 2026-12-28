---
name: agentic-learning-retrieve-similar-trajectories
title: What did we do last time, and did it work? (experience)
tags: [agents, memory]
difficulty: Intermediate
---

## Statement

An agent that has booked a hundred journeys should be better at the next one than at the first. So it keeps a record of each run: the task, the steps, and whether they led to the goal. When a new task comes, it looks for what was done in similar cases. It is tempting to take the steps of the most similar run that went well. But one success can be luck, and a plan that has worked in 8 of 10 cases is a better bet than one that has worked in its only one.

Write the class `Experience`.

- `add(task, steps, success)` stores a run: a text, a list of steps, and `True` or `False`.
- `best_plan(task)` returns the list of steps with the best score, or `None` if no stored task has a word in common with this one.

Two tasks are as similar as the share of words that they have in common:

$$\text{sim}(a, b) = \frac{|\text{words of } a \cap \text{words of } b|}{|\text{words of } a \cup \text{words of } b|}$$

All runs with the same steps speak for or against one plan. A run counts with its similarity to the new task:

$$\text{score(plan)} = \frac{\tfrac12 + \sum_{\text{successes}} \text{sim}}{1 + \sum_{\text{all runs}} \text{sim}}$$

### Example

To fly was tried once, for a very similar task, and it went well. The train was tried ten times, and nine of them went well.

```python
e = Experience()
e.add("travel to Rome in May", ["search flight", "book"], True)
for i in range(10):
    e.add("travel to Rome by train", ["search train", "book"], i != 4)
e.add("pay the bill", ["open bank", "pay"], True)
print(e.best_plan("travel to Rome in June"))
print(e.best_plan("pay the bill for the phone"))
print(e.best_plan("water the plants"), e.best_plan("cook dinner"))
```

```text output
['search train', 'book']
['open bank', 'pay']
['open bank', 'pay'] None
```

### Rules

- Words are what `split()` gives, in lower case.
- Runs with the similarity 0 do not count at all, and a plan that has no others is not considered.
- If two plans have the same score, the one that was stored first wins.
- The list that is returned belongs to the caller: changing it does not change what is stored.

### Hints

<details>
<summary>Hint 1: two sums for each plan</summary>

A dictionary from plan to the pair of sums is enough. What can be the key, if a list cannot?

</details>

<details>
<summary>Hint 2: the first of equal ones</summary>

`max` returns the first of several largest entries, and a dictionary keeps the order in which its keys came in.

</details>

## Theory

### What the half and the one do

Without them, a plan with a single success has the score 1 and beats everything. They are like two halves of an imagined run: one half success, one half failure. A plan about which nothing is known has the score ½. Real runs pull it away from there, and the more similar they are to the task, the more. In the example, a single run with a similarity of 2/3 gives 0.70, and nine good ones out of ten with 3/7 each give 0.82.

It is the same trick as with [reviews](problem-21-map-bernoulli-estimate): three votes that are all good say less than a hundred that are nearly all good.

### Failures are worth something

If only the successes are stored, a plan that fails nine times in ten looks as good as one that never fails. The runs that went wrong are what keeps the agent away from it.

## Explanation

The weights are the similarities, so a run about something else speaks only quietly. This is a vote of neighbors, with every neighbor weighted by how near it is ([the closer one counts more](problem-58-knn-regression)).

There is a weakness in it: a hundred runs that are only a little similar can outvote a single one that fits exactly. So real systems let only the nearest few vote.

Shared words are a crude measure. "Book a flight" and "reserve a plane" have one word in common, and a real system compares embeddings. The rest stays as it is.

What is not in here: the world changes. A plan that worked a year ago may lead to a page that no longer exists. Many systems let old runs count for less, and store with each run which version of the tools it has used.

## Afterwards

<details>
<summary>Why should an agent also store its failures?</summary>

Without them, a plan that works once in ten times looks as good as one that always works.

</details>

<details>
<summary>A plan worked in its only try, another one in 8 of 10. How does one compare them fairly?</summary>

Add an imagined half success to both and divide by the number of runs plus one. Then a single run moves the score only a little away from one half.

</details>
