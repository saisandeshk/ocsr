---
name: agentic-reciprocal-rank-fusion
title: "Merge two searches by their ranks"
tags: [agents, retrieval, ranking]
difficulty: Beginner
---

## Statement

A search by words finds names and error codes, and a search by meaning finds the same thought in other words. Good systems run both. But how do you merge the results? The first one gives scores like 23.7, the second one like 0.81. Added up, the first one decides alone.

Reciprocal rank fusion forgets the scores and keeps the places. In every list, a document gets points for its rank, counted from 1, and nothing for a list in which it is missing:

$$\text{points}(d) = \sum_{\text{lists with } d} \frac{1}{k + \text{rank}(d)}$$

- `reciprocal_rank_fusion(rankings, k=60)` takes several lists of document names, each with the best one first. It returns one list of all documents, the one with the most points first.
- `fuse_searches(searches, k=60)` takes the raw results: a list of dicts from names to scores, where a higher score is better. It ranks each one and returns the fused list.

### Example

Only `guide` is found by both searches. With the scores added up, the search by words decides alone. By ranks, being in both lists wins. A small $k$ favors the first places instead.

```python
by_words = {"log": 31.0, "guide": 19.5, "faq": 18.0}
by_meaning = {"intro": 0.83, "setup": 0.82, "guide": 0.81}
names = by_words | by_meaning
total = {d: by_words.get(d, 0) + by_meaning.get(d, 0) for d in names}
print(sorted(total, key=total.get, reverse=True))
print(fuse_searches([by_words, by_meaning]))
print(fuse_searches([by_words, by_meaning], k=0))
```

```text output
['log', 'guide', 'faq', 'intro', 'setup']
['guide', 'intro', 'log', 'setup', 'faq']
['intro', 'log', 'guide', 'setup', 'faq']
```

### Rules

- Every document is in the result once, also if only one list has it.
- Equal points, and equal scores within one search, are decided by name, in alphabetical order.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: one dict for all lists</summary>

A document collects points from several lists. Where do you keep them, and what does a document have that you see for the first time?

</details>

<details>
<summary>Hint 2: two keys at once</summary>

Most points first, but names in rising order. Which tuple, sorted from small to large, gives both?

</details>

## Explanation

The number $k$ says how much the top places count. With $k = 0$, the first place is worth 1 and the second 1/2, so a single first place beats almost everything. With $k = 60$, they are worth 1/61 and 1/62, nearly the same, and what counts is to be in both lists. The value 60 is from the original paper, where it was found by trying, and it has remained the default.

What is lost is how clear a decision was. A search that is sure about its first place and unsure about the rest cannot say so. In return, nothing has to be tuned, and a new search with a scale of its own can be added at any time.

The dicts are sorted by `(-score, name)`: numbers from large to small, names from small to large. The same key does the final sorting. Without the name, equal documents would stand in the order in which they were seen, and the result would depend on which search comes first.

Elasticsearch, OpenSearch and most vector databases have this built in, under the name RRF. Often a larger model then reads the first 50 documents and orders them again. It is called a reranker.

## Afterwards

<details>
<summary>Why are the scores of two searches not added up?</summary>

They have different scales. The search with the larger numbers would decide alone.

</details>

<details>
<summary>What does the constant k do in rank fusion?</summary>

It makes the top places more equal. The larger it is, the more it counts to be in several lists.

</details>
